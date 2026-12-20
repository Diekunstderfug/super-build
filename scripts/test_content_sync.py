"""Exercise content-only safety checks without talking to a live workspace."""
import unittest

import install_multica as installer


class ContentSyncTests(unittest.TestCase):
    def test_context_is_preserved_per_role_and_never_imported_from_this_host(self):
        footer = 'Runtime tools provisioned for this configured host: `/remote/venv/bin`. Use remote tools.'
        self.assertEqual(installer.runtime_footer('old prompt\n\n' + footer + '\n'), '\n' + footer + '\n')
        self.assertEqual(installer.runtime_footer('old prompt\n'), '')
        for prompt in (footer + '\n' + footer + '\n', 'prompt\n' + footer + '\nmanual note'):
            with self.assertRaises(installer.InstallError):
                installer.runtime_footer(prompt)

    def test_detects_drift_even_if_new_prompt_still_matches(self):
        prior = {'agent:Lead': {'model': 'a', 'runtime_id': 'one', 'runtime_config': {'x': 1},
                                'thinking_level': 'high', 'max_concurrent_tasks': 3,
                                'binding_ids': ['a'], 'footer': 'host data'}}
        installer.verify_preserved(prior, prior.copy())
        for key in prior['agent:Lead']:
            changed = {'agent:Lead': {**prior['agent:Lead'], key: 'changed'}}
            with self.subTest(key=key), self.assertRaisesRegex(installer.InstallError, 'Lead'):
                installer.verify_preserved(prior, changed)
        with self.assertRaises(installer.InstallError):
            installer.verify_preserved(prior, {})
