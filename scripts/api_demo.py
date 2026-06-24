import os
import time
from typing import Any, Dict, List, Optional

import requests

from config import CHECK_INTERVAL, DEFAULT_TOOLBOX, DEFAULT_WORKSPACE_ID, MAX_WAIT_TIME


COMPLETION_KEYWORDS = ["task complete", "completed", "finished", "done", "all tasks completed"]
QUESTION_INDICATORS = ["?", "need", "whether", "should", "next"]


class AdamAPIClient:
    """Small client for the Sidereus Adam API used by benchmark scripts."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.jwt_token: Optional[str] = None
        self.session = requests.Session()

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.jwt_token:
            headers["Authorization"] = f"Bearer {self.jwt_token}"
        return headers

    def login(self, username: str, password: str) -> Dict[str, Any]:
        """Log in and store the JWT token for later requests."""
        response = self.session.post(
            f"{self.base_url}/api/login",
            json={"username": username, "password": password},
            headers=self._get_headers(),
        )
        response.raise_for_status()
        result = response.json()
        if not (result.get("success") and result.get("jwt")):
            raise RuntimeError(f"Login failed: {result.get('message', 'unknown error')}")
        self.jwt_token = result["jwt"]
        return result

    def get_user_info(self) -> Dict[str, Any]:
        """Return the current authenticated user metadata."""
        response = self.session.get(f"{self.base_url}/api/me", headers=self._get_headers())
        response.raise_for_status()
        return response.json()

    def upload_file(self, file_path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
        """Upload a local file and optionally attach it to an existing task."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(file_path)

        data = {"taskId": task_id} if task_id else {}
        headers = {"Authorization": f"Bearer {self.jwt_token}"} if self.jwt_token else {}
        with open(file_path, "rb") as file_handle:
            response = self.session.post(
                f"{self.base_url}/api/upload",
                files={"file": file_handle},
                data=data,
                headers=headers,
            )
        response.raise_for_status()
        result = response.json()
        if not result.get("success"):
            raise RuntimeError(f"File upload failed: {result.get('message', 'unknown error')}")
        return result

    def create_agent_task(
        self,
        message: str,
        toolbox: str = DEFAULT_TOOLBOX,
        workspace_id: Optional[int] = DEFAULT_WORKSPACE_ID,
        file_ids: Optional[List[str]] = None,
        llm_model: str = "default",
    ) -> Dict[str, Any]:
        """Create a new agent task."""
        payload: Dict[str, Any] = {"message": message, "toolbox": toolbox, "llm_model": llm_model}
        if workspace_id:
            payload["workspace_id"] = workspace_id
        if file_ids:
            payload["fileIds"] = file_ids

        response = self.session.post(f"{self.base_url}/api/message", json=payload, headers=self._get_headers())
        response.raise_for_status()
        result = response.json()
        if not result.get("success"):
            raise RuntimeError(f"Task creation failed: {result.get('message', 'unknown error')}")
        return result

    def get_task_detail(self, task_id: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """Fetch task metadata and messages."""
        params = {"limit": limit} if limit else {}
        response = self.session.get(
            f"{self.base_url}/api/task/{task_id}",
            params=params,
            headers=self._get_headers(),
        )
        response.raise_for_status()
        result = response.json()
        if not result.get("success"):
            raise RuntimeError(f"Task detail request failed: {result.get('message', 'unknown error')}")
        return result

    def send_continue_message(
        self,
        task_id: str,
        message: str,
        toolbox: Optional[str] = None,
        file_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Send a follow-up message to an existing task."""
        payload: Dict[str, Any] = {"message": message}
        if toolbox:
            payload["toolbox"] = toolbox
        if file_ids:
            payload["fileIds"] = file_ids
        response = self.session.post(
            f"{self.base_url}/api/message/{task_id}",
            json=payload,
            headers=self._get_headers(),
        )
        response.raise_for_status()
        result = response.json()
        if not result.get("success"):
            raise RuntimeError(f"Message request failed: {result.get('message', 'unknown error')}")
        return result

    def is_task_thinking(self, task_id: str) -> bool:
        """Return whether the task is still running on the server."""
        return bool(self.get_task_detail(task_id).get("isThinking", False))

    def get_task_messages(self, task_id: str) -> List[Dict[str, Any]]:
        """Return all messages for a task."""
        return self.get_task_detail(task_id).get("messages", [])

    def get_latest_assistant_message(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Return the latest assistant message, if one exists."""
        for message in reversed(self.get_task_messages(task_id)):
            if message.get("role") == "assistant":
                return message
        return None

    def is_task_really_completed(self, task_id: str) -> bool:
        """Heuristically decide whether a task is complete enough to stop follow-up prompts."""
        if self.is_task_thinking(task_id):
            return False
        latest_message = self.get_latest_assistant_message(task_id)
        if not latest_message:
            return False
        content = latest_message.get("content", "").lower()
        if any(keyword in content for keyword in COMPLETION_KEYWORDS):
            return True
        if len(content.strip()) < 50:
            return False
        if any(indicator in content for indicator in QUESTION_INDICATORS):
            return False
        return True

    def wait_for_task_completion(
        self,
        task_id: str,
        max_wait_time: int = MAX_WAIT_TIME,
        check_interval: int = CHECK_INTERVAL,
    ) -> Dict[str, Any]:
        """Poll until the task stops running or the timeout is reached."""
        start_time = time.time()
        while time.time() - start_time < max_wait_time:
            detail = self.get_task_detail(task_id)
            if not detail.get("isThinking", False):
                return detail
            time.sleep(check_interval)
        return self.get_task_detail(task_id)

    def smart_wait_and_interact(
        self,
        task_id: str,
        continue_messages: List[str],
        max_wait_time: int = MAX_WAIT_TIME,
    ) -> Dict[str, Any]:
        """Poll and send follow-up prompts until the completion heuristic passes."""
        message_index = 0
        while True:
            self.wait_for_task_completion(task_id, max_wait_time)
            if self.is_task_really_completed(task_id):
                break
            self.send_continue_message(task_id, continue_messages[message_index % len(continue_messages)])
            message_index += 1
        return self.get_task_detail(task_id)

    def print_task_messages(self, task_id: str) -> None:
        """Print task messages in chronological order."""
        for message in self.get_task_messages(task_id):
            role = message.get("role", "unknown")
            created_at = message.get("createdAt", "")
            content = message.get("content", "")
            print(f"[{created_at}] {role}: {content}")
