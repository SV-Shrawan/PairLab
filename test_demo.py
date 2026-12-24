"""Exercise the actual HTTP and WebSocket endpoints in a disposable database."""
import unittest

from aiohttp import CookieJar, WSServerHandshakeError
from aiohttp.test_utils import TestClient, TestServer, unused_port

from app import create_app
from merge import merge


class MergeTests(unittest.TestCase):
    def test_two_independent_edits(self):
        self.assertEqual(merge("a\nb\n", "A\nb\n", "a\nB\n"), "A\nB\n")

    def test_conflicting_inserts(self):
        self.assertIsNone(merge("a", "x\na", "y\na"))

    def test_overlapping_edits(self):
        self.assertIsNone(merge("a", "A", "B"))

    def test_same_change_once(self):
        self.assertEqual(merge("a", "x\na", "x\na"), "x\na")


class LiveTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        port = unused_port()
        self.origin = f'http://127.0.0.1:{port}'
        self.app = create_app(':memory:', self.origin)
        self.server = TestServer(self.app, port=port)
        await self.server.start_server()
        self.addAsyncCleanup(self.server.close)
        self.a, self.b = [TestClient(self.server, cookie_jar=CookieJar(unsafe=True)) for _ in range(2)]
        for client in [self.a, self.b]:
            self.addAsyncCleanup(client.close)
        self.key = (await self.post(self.a, 'register', name='A'))['key']
        await self.post(self.b, 'register', name='B')
        self.room = (await self.post(self.a, 'create', name='Review'))['room']

    async def post(self, client, action, expected=200, **data):
        r = await client.post('/api/'+action, json=data, headers={'Origin':self.origin})
        self.assertEqual(r.status, expected, await r.text())
        if expected == 200:
            return await r.json()

    async def connect(self, client):
        ws = await client.ws_connect('/ws/'+str(self.room), origin=self.origin)
        self.addAsyncCleanup(ws.close)
        return ws

    async def wait(self, ws, condition):
        for _ in range(20):
            msg = await ws.receive_json(timeout=3)
            if condition(msg):
                return msg
        self.fail("Expected socket event missing")

    async def test_login_and_signout(self):
        await self.post(self.a, 'logout')
        await self.post(self.a, 'create', 401, name='fail')
        await self.post(self.a, 'login', 401, key='invalid')
        result = await self.post(self.a, 'login', key=self.key)
        self.assertEqual(result['rooms'][0]['id'], self.room)

    async def test_invite_and_access(self):
        with self.assertRaises(WSServerHandshakeError):
            await self.connect(self.b)
        await self.post(self.b, 'invite', 403, room=self.room)
        code = (await self.post(self.a, 'invite', room=self.room))['invite']
        await self.post(self.b, 'join', code=code)
        await self.post(self.b, 'join', 403, code=code)
        with self.assertRaises(WSServerHandshakeError):
            await self.a.ws_connect('/ws/'+str(self.room), origin='https://example.org')

    async def test_sync_merge_conflict(self):
        code = (await self.post(self.a, 'invite', room=self.room))['invite']
        await self.post(self.b, 'join', code=code)
        a, b = await self.connect(self.a), await self.connect(self.b)
        first = await self.wait(a, lambda m: len(m.get('peers', [])) == 2)
        text = first['src']
        await a.send_json(dict(action='save', rev=1, src=text.replace('collect', 'record')))
        await self.wait(b, lambda m: m.get('rev') == 2)
        await b.send_json(dict(action='save', rev=1, src=text.replace('return items', 'return len(items)')))
        merged = await self.wait(a, lambda m: m.get('rev') == 3)
        self.assertIn('record', merged['src'])
        self.assertIn('len(items)', merged['src'])
        await a.send_json(dict(action='save', rev=1, src=text.replace('collect', 'other')))
        conflict = await self.wait(a, lambda m: m.get('conflict'))
        self.assertEqual(conflict['src'], merged['src'])

    async def test_review_and_compare(self):
        a = await self.connect(self.a)
        initial = await a.receive_json(timeout=3)
        for rev, src in [(1,initial['src']), (2, 'x = 1')]:
            if rev == 2:
                await a.send_json(dict(action='save', rev=1, src=src))
                await self.wait(a, lambda m:m.get('ack'))
            await a.send_json(dict(action='review', rev=rev, src=src))
            await self.wait(a, lambda m:m.get('jobs') and m['jobs'][0]['rev']==rev and m['jobs'][0]['state']=='done')
        await a.send_json(dict(action='compare'))
        result = (await self.wait(a, lambda m:'comparison' in m))['comparison']
        self.assertIn('Mutable', result['versions'][0]['result'])
        self.assertIn('No syntax', result['versions'][1]['result'])
        self.room = (await self.post(self.b, 'create', name='Isolated'))['room']
        b = await self.connect(self.b)
        await b.send_json(dict(action='compare'))
        self.assertEqual((await self.wait(b, lambda m:'comparison' in m))['comparison']['versions'], [])

    async def test_unconfigured_cloud_denied(self):
        a = await self.connect(self.a)
        initial = await a.receive_json(timeout=3)
        await a.send_json(dict(action='review', rev=1, src=initial['src'], cloud=True))
        result = await self.wait(a, lambda m:'error' in m)
        self.assertIn('unavailable', result['error'])

    async def test_reject_credential_before_broadcast(self):
        a = await self.connect(self.a)
        initial = await a.receive_json(timeout=3)
        await a.send_json(dict(action='save', rev=1, src='api_key = "example"'))
        result = await self.wait(a, lambda m:'error' in m)
        self.assertIn('credential', result['error'])
        other = await self.connect(self.a)
        self.assertEqual((await other.receive_json(timeout=3))['src'], initial['src'])

    async def test_assets(self):
        for path in ['/', '/style.css', '/studio.js']:
            response = await self.a.get(path)
            self.assertEqual(response.status, 200)
            self.assertTrue(await response.read())


if __name__ == '__main__':
    unittest.main()
