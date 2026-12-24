"""List model IDs from your own local OmniRoute instance without sending chat requests."""
import argparse
import getpass
import json
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def names(data, key=''):
    result = set()
    for row in data.get('data', []):
        name = row.get('id', '') if isinstance(row, dict) else ''
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_./:@+-]{1,150}', name):
            continue
        if (key and key in name) or re.search(r'sk-|nvapi-|gsk_|github_pat_|ghp_|AIza|[a-zA-Z0-9_]{35,}', name):
            continue
        result.add(name)
    return sorted(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=20128)
    parser.add_argument('--auth', action='store_true', help='Prompt privately for a local OmniRoute key')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('Invalid port')
    if args.auth and not sys.stdin.isatty():
        parser.error('Use an interactive terminal.')
    key = getpass.getpass('Local OmniRoute key: ').strip() if args.auth else ''
    request = Request(f'http://127.0.0.1:{args.port}/v1/models')
    if key:
        request.add_header('Authorization', 'Bearer '+key)
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=5) as response:
            ids = names(json.loads(response.read(4000000)), key)
    except HTTPError as exc:
        sys.exit('Check local credentials with --auth.' if exc.code in (401,403) else 'Check your OmniRoute port.')
    except (URLError, OSError, ValueError, AttributeError, TypeError):
        sys.exit('Cannot read model list. Start OmniRoute and check --port.')
    print(json.dumps(ids, indent=2))


if __name__ == '__main__':
    main()
