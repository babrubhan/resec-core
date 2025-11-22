import os
import json

from celery import Task
from celery.utils.log import get_task_logger
from celery.worker.request import Request
from django.utils import timezone
from redis import Redis

from resec.common_func import (
    fmt_traceback,
    get_output_file_name,
    get_task_cache_key,
    get_traceback_path
)
from resec.definitions import *
from resec.settings import *

from apps.scanEngine.models import EngineType
from apps.startScan.models import ScanActivity, ScanHistory, SubScan


logger = get_task_logger(__name__)

# -----------------------------------------------------
# Redis cache client
# -----------------------------------------------------
cache = None
if 'CELERY_BROKER_URL' in os.environ:
    cache = Redis.from_url(os.environ['CELERY_BROKER_URL'])


class resecRequest(Request):
    success_msg = ''
    retry_msg = ''


class resecTask(Task):
    """
    Custom Celery task for resec.

    Features:
    - Tracks task execution (ScanActivity)
    - Caches task result (optional)
    - Generates result files + traceback files
    - Sends notifications to Discord/Slack/Telegram
    """

    Request = resecRequest

    @property
    def status_str(self):
        return CELERY_TASK_STATUS_MAP.get(self.status)

    # -------------------------------------------------------
    # Celery Task Entry Point
    # -------------------------------------------------------
    def __call__(self, *args, **kwargs):
        self.result = None
        self.error = None
        self.traceback = None
        self.output_path = None
        self.status = RUNNING_TASK

        # Task name
        self.task_name = self.name.split('.')[-1]
        self.description = kwargs.get('description') or ' '.join(self.task_name.split('_')).capitalize()
        logger = get_task_logger(self.task_name)

        # CAUTION: 'ctx' carries scan/subscan state
        ctx = kwargs.get('ctx', {})
        self.track = ctx.pop('track', True)

        self.scan_id = ctx.get('scan_history_id')
        self.subscan_id = ctx.get('subscan_id')
        self.engine_id = ctx.get('engine_id')

        self.filename = ctx.get('filename')
        self.starting_point_path = ctx.get('starting_point_path', '')
        self.excluded_paths = ctx.get('excluded_paths', [])
        self.results_dir = ctx.get('results_dir', resec_RESULTS)
        self.yaml_configuration = ctx.get('yaml_configuration', {})
        self.out_of_scope_subdomains = ctx.get('out_of_scope_subdomains', [])
        self.history_file = f'{self.results_dir}/commands.txt'

        # ORM objects
        self.scan = ScanHistory.objects.filter(pk=self.scan_id).first()
        self.subscan = SubScan.objects.filter(pk=self.subscan_id).first()
        self.engine = EngineType.objects.filter(pk=self.engine_id).first()
        self.domain = self.scan.domain if self.scan else None
        self.domain_id = self.domain.id if self.domain else None
        self.subdomain = self.subscan.subdomain if self.subscan else None
        self.subdomain_id = self.subdomain.id if self.subdomain else None
        self.activity_id = None

        # Default result file name
        if not self.filename:
            self.filename = get_output_file_name(
                self.scan_id,
                self.subscan_id,
                f'{self.task_name}.txt'
            )
            if self.task_name == 'screenshot':
                self.filename = 'Requests.csv'

        self.output_path = f'{self.results_dir}/{self.filename}'

        # -------------------------------------------------------
        # Skip task if not part of engine pipeline
        # -------------------------------------------------------
        if resec_RECORD_ENABLED:
            if self.engine:
                dependent_tasks = {
                    'dalfox_xss_scan': 'vulnerability_scan',
                    'crlfuzz': 'vulnerability_scan',
                    'nuclei_scan': 'vulnerability_scan',
                    'nuclei_individual_severity_module': 'vulnerability_scan',
                    's3scanner': 'vulnerability_scan'
                }

                if (
                    self.track
                    and self.task_name not in self.engine.tasks
                    and dependent_tasks.get(self.task_name) not in self.engine.tasks
                ):
                    logger.debug(
                        f'Task {self.name} is not in engine "{self.engine.engine_name}". Skipping.'
                    )
                    return

            if self.track:
                logger.warning(f'Task {self.task_name} is RUNNING')
                self.create_scan_activity()

        # -------------------------------------------------------
        # CACHE: Retrieve result if exists
        # -------------------------------------------------------
        if resec_CACHE_ENABLED:
            record_key = get_task_cache_key(self.name, *args, **kwargs)
            cached = cache.get(record_key) if cache else None

            if cached and cached != b'null':
                self.status = SUCCESS_TASK
                logger.warning(f'Task {self.task_name} status is SUCCESS (CACHED)')

                if resec_RECORD_ENABLED and self.track:
                    self.update_scan_activity()

                return json.loads(cached)

        # -------------------------------------------------------
        # RUN TASK
        # -------------------------------------------------------
        try:
            self.result = self.run(*args, **kwargs)
            self.status = SUCCESS_TASK

        except Exception as exc:
            self.status = FAILED_TASK
            self.error = repr(exc)
            self.traceback = fmt_traceback(exc)
            self.result = self.traceback

            self.output_path = get_traceback_path(
                self.task_name,
                self.results_dir,
                self.scan_id,
                self.subscan_id
            )

            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

            if resec_RAISE_ON_ERROR:
                raise exc

            logger.exception(exc)

        finally:
            self.write_results()

            if resec_RECORD_ENABLED and self.track:
                msg = f'Task {self.task_name} status is {self.status_str}'
                if self.error:
                    msg += f' | Error: {self.error}'
                logger.warning(msg)
                self.update_scan_activity()

        # -------------------------------------------------------
        # CACHE: Save result
        # -------------------------------------------------------
        if resec_CACHE_ENABLED and cache and self.status == SUCCESS_TASK:
            cache.set(record_key, json.dumps(self.result))
            cache.expire(record_key, 600)  # 10 minutes

        return self.result

    # -------------------------------------------------------
    # Write results to disk
    # -------------------------------------------------------
    def write_results(self):
        if not self.result or not self.output_path:
            return False

        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

        with open(self.output_path, 'w') as f:
            if isinstance(self.result, (dict, list)):
                json.dump(self.result, f, indent=4)
            else:
                f.write(self.result)

        logger.warning(f'Wrote {self.task_name} results to {self.output_path}')

    # -------------------------------------------------------
    # ScanActivity lifecycle
    # -------------------------------------------------------
    def create_scan_activity(self):
        if not self.track:
            return

        celery_id = self.request.id
        self.activity = ScanActivity(
            name=self.task_name,
            title=self.description,
            time=timezone.now(),
            status=RUNNING_TASK,
            celery_id=celery_id
        )
        self.activity.save()
        self.activity_id = self.activity.id

        if self.scan:
            self.activity.scan_of = self.scan
            self.activity.save()

            self.scan.celery_ids.append(celery_id)
            self.scan.save()

        if self.subscan:
            self.subscan.celery_ids.append(celery_id)
            self.subscan.save()

        self.notify()

    def update_scan_activity(self):
        if not self.track:
            return

        trimmed_error = None
        if self.error:
            trimmed_error = self.error[:288] + '...[trimmed]' if len(self.error) > 300 else self.error

        self.activity.status = self.status
        self.activity.error_message = trimmed_error
        self.activity.traceback = self.traceback
        self.activity.time = timezone.now()
        self.activity.save()

        self.notify()

    # -------------------------------------------------------
    # Notifications
    # -------------------------------------------------------
    def notify(self, name=None, severity=None, fields=None, add_meta_info=True):
        from resec.tasks import send_task_notif  # Local import to avoid cycles

        return send_task_notif.delay(
            name or self.task_name,
            status=self.status_str,
            result=self.result,
            traceback=self.traceback,
            output_path=self.output_path,
            scan_history_id=self.scan_id,
            engine_id=self.engine_id,
            subscan_id=self.subscan_id,
            severity=severity,
            add_meta_info=add_meta_info,
            update_fields=fields or {}
        )

    def s(self, *args, **kwargs):
        return super().s(*args, **kwargs)
