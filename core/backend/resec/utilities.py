import os
import re
import validators

# Safe import to avoid circular celery imports
from celery import current_task
from celery.utils.log import ColorFormatter


def is_safe_path(basedir, path, follow_symlinks=True):
    if follow_symlinks:
        matchpath = os.path.realpath(path)
    else:
        matchpath = os.path.abspath(path)
    return basedir == os.path.commonpath((basedir, matchpath))


def remove_lead_and_trail_slash(s):
    if s.startswith('/'):
        s = s[1:]
    if s.endswith('/'):
        s = s[:-1]
    return s


def get_time_taken(latest, earlier):
    duration = latest - earlier
    days, seconds = duration.days, duration.seconds

    hours = days * 24 + seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60

    if not hours and not minutes:
        return f'{seconds} seconds'
    if not hours:
        return f'{minutes} minutes'
    if not minutes:
        return f'{hours} hours'

    return f'{hours} hours {minutes} minutes'


def return_iterable(value):
    if isinstance(value, (list, tuple, set)):
        return value
    return [value]


class resecTaskFormatter(ColorFormatter):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.get_current_task = lambda: current_task

    def format(self, record):
        task = self.get_current_task()

        if task and task.request:
            task_name = '/'.join(task.name.replace('tasks.', '').split('.'))
            record.__dict__.update(
                task_id=task.request.id,
                task_name=task_name
            )
        else:
            record.__dict__.setdefault(
                'task_name', f'{record.module}.{record.funcName}'
            )
            record.__dict__.setdefault('task_id', '')

        return super().format(record)


def get_gpt_vuln_input_description(title, path):
    return (
        f'Vulnerability Title: {title}\n'
        f'Vulnerable URL: {path}'
    )


def replace_nulls(obj):
    if isinstance(obj, str):
        return obj.replace("\x00", "")
    if isinstance(obj, list):
        return [replace_nulls(i) for i in obj]
    if isinstance(obj, dict):
        return {k: replace_nulls(v) for k, v in obj.items()}
    return obj


def is_valid_url(url, validate_only_http_scheme=True):
    if not url:
        return False

    if ' ' in url:
        return False

    if not validators.url(url):
        return False

    if validate_only_http_scheme:
        return url.startswith('http://') or url.startswith('https://')

    return True


class SubdomainScopeChecker:
    """
    Utility to check if a subdomain is out of scope.
    Supports both regex and plain text patterns.
    """

    def __init__(self, patterns):
        self.regex_patterns = set()
        self.plain_patterns = set()
        self.load_patterns(patterns)

    def load_patterns(self, patterns):
        for pattern in patterns:
            if not pattern:
                continue
            try:
                self.regex_patterns.add(
                    re.compile(pattern, re.IGNORECASE)
                )
            except re.error:
                self.plain_patterns.add(pattern.lower())

    def is_out_of_scope(self, subdomain):
        sub = subdomain.lower()
        if sub in self.plain_patterns:
            return True
        return any(regex.search(sub) for regex in self.regex_patterns)


def sorting_key(subdomain):
    status = subdomain.get('http_status', 0)

    if 200 <= status <= 299:
        return 1
    if 300 <= status <= 399:
        return 2
    if 400 <= status <= 499:
        return 3
    return 4
