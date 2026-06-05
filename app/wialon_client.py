import json
from typing import Any

import requests


class WialonError(RuntimeError):
    pass


class WialonClient:
    def __init__(self, base_url: str, token: str, timeout: int = 90):
        self.base_url = base_url
        self.token = token
        self.timeout = timeout
        self.sid: str | None = None

    def call(self, svc: str, params: dict[str, Any] | None = None) -> Any:
        payload = {'svc': svc, 'params': json.dumps(params or {}, ensure_ascii=False)}
        if self.sid:
            payload['sid'] = self.sid
        response = requests.post(self.base_url, data=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            err = data.get('error')
            if err not in (None, 0):
                raise WialonError(f'Wialon API error svc={svc}: {data}')
        return data

    def login(self) -> str:
        data = self.call('token/login', {'token': self.token})
        sid = data.get('eid') if isinstance(data, dict) else None
        if not sid:
            raise WialonError(f'Login failed: {data}')
        self.sid = sid
        return sid

    def logout(self) -> None:
        if self.sid:
            try:
                self.call('core/logout', {})
            finally:
                self.sid = None

    def exec_report(
        self,
        resource_id: int,
        template_id: int,
        object_id: int,
        object_sec_id: int,
        ts_from: int,
        ts_to: int,
    ) -> dict[str, Any]:
        return self.call(
            'report/exec_report',
            {
                'reportResourceId': resource_id,
                'reportTemplateId': template_id,
                'reportObjectId': object_id,
                'reportObjectSecId': object_sec_id,
                'interval': {'from': ts_from, 'to': ts_to, 'flags': 0},
            },
        )

    def get_result_rows(self, table_index: int, index_from: int = 0, index_to: int = 9999) -> Any:
        return self.call(
            'report/get_result_rows',
            {'tableIndex': table_index, 'indexFrom': index_from, 'indexTo': index_to},
        )
