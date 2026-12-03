import logging
import math
import time

import requests
import urllib3

# The charger uses a self-signed certificate.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

LOGIN_PATH = '/api/v1/auth/login'
CT_COIL_PATH = '/api/v1/evse-settings/ct-coil-measured-current'
TOKEN_MAX_AGE_SECONDS = 240     # the charger's tokens last about 5 minutes
MAX_FAILED_LOGIN_REPLIES = 3    # the charger locks the password after 5 failed logins


class AuthError(Exception):
    """The login failed in a way that must not be retried automatically.

    The charger locks the password (PUK needed) after a few failed logins.
    """


class IdCharger:
    """Reads the CT coil currents from the VW ID. Charger local API (read only)."""

    def __init__(self, host, password, timeout=10):
        host = host.strip().rstrip('/')
        if not host.startswith(('http://', 'https://')):
            host = 'https://' + host
        self.base_url = host
        self._password = password
        self._timeout = timeout
        self._session = requests.Session()
        self._session.verify = False
        self._token = None
        self._token_time = 0.0
        self._failed_login_replies = 0

    def _login(self):
        logging.info("Logging in on ID Charger at %s", self.base_url)
        # Network errors (no reply) raise here and are retried by the caller:
        # they never reach the charger's password check.
        response = self._session.post(self.base_url + LOGIN_PATH,
                                      json={'password': self._password},
                                      timeout=self._timeout)
        if 400 <= response.status_code < 500:
            raise AuthError("login got HTTP %d, check host and password" % response.status_code)
        token = None
        if response.ok:
            try:
                body = response.json()
                token = body.get('access_token') if isinstance(body, dict) else None
            except ValueError:
                token = None
            if not token:
                raise AuthError("login reply HTTP %d has no access token" % response.status_code)
        if not token:
            # Any other reply (e.g. 5xx) might still count as a failed login on the charger.
            self._failed_login_replies += 1
            if self._failed_login_replies >= MAX_FAILED_LOGIN_REPLIES:
                raise AuthError("login failed %d times in a row (last HTTP %d)"
                                % (self._failed_login_replies, response.status_code))
            response.raise_for_status()
            raise RuntimeError("login failed, HTTP %d" % response.status_code)
        self._failed_login_replies = 0
        self._token = token
        self._token_time = time.monotonic()
        logging.info("Logged in on ID Charger")

    def read_ct_currents(self):
        """Return (CT1, CT2, CT3) in A.

        Logs in when there is no token or it is old, and once more if the charger
        rejects the token (HTTP 401/403).
        """
        if self._token and time.monotonic() - self._token_time > TOKEN_MAX_AGE_SECONDS:
            self._token = None
        for attempt in (1, 2):
            if self._token is None:
                self._login()
            response = self._session.get(self.base_url + CT_COIL_PATH,
                                         headers={'Authorization': 'Bearer ' + self._token},
                                         timeout=self._timeout)
            if response.status_code in (401, 403) and attempt == 1:
                logging.info("Access token rejected, logging in again")
                self._token = None
                continue
            if not response.ok:
                self._token = None
                response.raise_for_status()
            data = response.json()
            values = tuple(float(data[key]) for key in ('CT1', 'CT2', 'CT3'))
            if not all(math.isfinite(v) for v in values):
                raise ValueError("non-finite CT value: %r" % (values,))
            return values
        raise RuntimeError("unreachable")

    def close(self):
        self._session.close()
