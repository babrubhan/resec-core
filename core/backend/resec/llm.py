# Updated llm.py
# Full revised version
import openai
import re
from resec.common_func import get_open_ai_key, parse_llm_vulnerability_report
from resec.definitions import (
    VULNERABILITY_DESCRIPTION_SYSTEM_MESSAGE,
    ATTACK_SUGGESTION_GPT_SYSTEM_PROMPT,
    OLLAMA_INSTANCE
)
from langchain_community.llms import Ollama
from apps.dashboard.models import OllamaSettings


class LLMVulnerabilityReportGenerator:
    def __init__(self, logger):
        selected_model = OllamaSettings.objects.first()
        self.model_name = selected_model.selected_model if selected_model else "gpt-4o-mini"
        self.use_ollama = selected_model.use_ollama if selected_model else False
        self.logger = logger

    def _get_prompt(self, system_message, user_message):
        system_clean = re.sub(r"\t", "", system_message)
        return f"{system_clean}\nUser: {user_message}" if self.use_ollama else system_clean

    def _call_openai(self, system_prompt, user_message):
        key_obj = get_open_ai_key()
        if not key_obj:
            return None, "OpenAI API Key not set"

        try:
            openai.api_key = key_obj
            gpt_response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
            )
            return gpt_response["choices"][0]["message"]["content"], None
        except Exception as e:
            return None, str(e)

    def _call_ollama(self, prompt):
        llm = Ollama(base_url=OLLAMA_INSTANCE, model=self.model_name)
        return llm.invoke(prompt)

    def get_vulnerability_description(self, description):
        self.logger.info(f"Generating Vulnerability Description for: {description}")

        if self.use_ollama:
            prompt = self._get_prompt(VULNERABILITY_DESCRIPTION_SYSTEM_MESSAGE, description)
            self.logger.info("Using Ollama for Vulnerability Description Generation")
            response_content = self._call_ollama(prompt)
        else:
            self.logger.info("Using OpenAI API for Vulnerability Description Generation")
            system_prompt = self._get_prompt(VULNERABILITY_DESCRIPTION_SYSTEM_MESSAGE, description)
            response_content, err = self._call_openai(system_prompt, description)
            if err:
                return {"status": False, "error": err}

        parsed = parse_llm_vulnerability_report(response_content)
        if not parsed:
            return {"status": False, "error": "Failed to parse LLM response"}

        return {
            "status": True,
            "description": parsed.get("description", ""),
            "impact": parsed.get("impact", ""),
            "remediation": parsed.get("remediation", ""),
            "references": parsed.get("references", []),
        }


class LLMAttackSuggestionGenerator:
    def __init__(self, logger):
        selected_model = OllamaSettings.objects.first()
        self.model_name = selected_model.selected_model if selected_model else "gpt-4o-mini"
        self.use_ollama = selected_model.use_ollama if selected_model else False
        self.logger = logger

    def _get_prompt(self, system_message, user_message):
        system_clean = re.sub(r"\t", "", system_message)
        return f"{system_clean}\nUser: {user_message}" if self.use_ollama else system_clean

    def _call_openai(self, system_prompt, user_input):
        key_obj = get_open_ai_key()
        if not key_obj:
            return None, "OpenAI API Key not set"

        try:
            openai.api_key = key_obj
            gpt_response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input},
                ],
            )
            return gpt_response["choices"][0]["message"]["content"], None
        except Exception as e:
            return None, str(e)

    def _call_ollama(self, prompt):
        llm = Ollama(base_url=OLLAMA_INSTANCE, model=self.model_name)
        return llm.invoke(prompt)

    def get_attack_suggestion(self, user_input):
        self.logger.info("Generating Attack Suggestion")

        if self.use_ollama:
            prompt = self._get_prompt(ATTACK_SUGGESTION_GPT_SYSTEM_PROMPT, user_input)
            self.logger.info("Using Ollama for Attack Suggestion Generation")
            response_content = self._call_ollama(prompt)
        else:
            self.logger.info("Using OpenAI API for Attack Suggestion Generation")
            system_prompt = self._get_prompt(ATTACK_SUGGESTION_GPT_SYSTEM_PROMPT, user_input)
            response_content, err = self._call_openai(system_prompt, user_input)
            if err:
                return {"status": False, "error": err, "input": user_input}

        return {
            "status": True,
            "description": response_content,
            "input": user_input,
        }
