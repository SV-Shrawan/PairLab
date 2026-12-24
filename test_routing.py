import unittest
from unittest.mock import MagicMock, AsyncMock

from inspect_models import names
from routing import CLOUD, LOCAL, POOL, SECRET, cloud_payload, generate, order


def response(status, data):
    ctx = MagicMock()
    obj = ctx.__aenter__.return_value
    obj.status = status
    obj.json = AsyncMock(return_value=data)
    return ctx


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    def test_free_only(self):
        self.assertEqual(order('a/b:free,a/b:free'), ['a/b:free',POOL])
        for invalid in ['a/b', 'a/b:free:online', 'auto', 'openrouter/auto']:
            with self.assertRaises(ValueError):
                cloud_payload(invalid, [])
        self.assertEqual(set(cloud_payload(POOL, [])['provider']['max_price'].values()), {0})

    def test_inventory(self):
        self.assertEqual(names({'data':[{'id':'a/b:free'}, {'id':'private'}, {'id':'sk-'+'x'*30}]},
                               'private'), ['a/b:free'])
        self.assertTrue(SECRET.search('token = "example"'))

    async def test_fallback(self):
        client = MagicMock()
        client.post.side_effect = [
            response(503, {}),
            response(200, {'choices':[{'message':{'content':'helpful'}}], 'model':'nvidia/mock'})]
        result = await generate(client, [], 'temporary', 'local')
        self.assertEqual(result,'nvidia/mock\nhelpful')
        for call in client.post.call_args_list:
            self.assertEqual(call.args[0], CLOUD)
            self.assertFalse(call.kwargs['allow_redirects'])
            self.assertNotIn('temporary', str(call.kwargs['json']))

    async def test_exhaustion_stops_cloud(self):
        client = MagicMock()
        client.post.side_effect = [response(429,{}), response(200,{'message':{'content':'local reply'}})]
        result = await generate(client, [], 'temporary', 'local')
        self.assertIn('local reply',result)
        last = client.post.call_args
        self.assertEqual(last.args[0], LOCAL)
        self.assertNotIn('headers', last.kwargs)

    async def test_no_cloud_by_default(self):
        client = MagicMock()
        self.assertIsNone(await generate(client, []))
        client.post.assert_not_called()
