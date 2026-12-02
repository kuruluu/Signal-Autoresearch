import os
import unittest
from unittest.mock import patch
from researchlab.checkpoint import autonomous_commit_env

class CheckpointAuthorship(unittest.TestCase):
    def test_autonomous_identity_is_scoped_without_mutating_parent(self):
        with patch.dict(os.environ, {'GIT_AUTHOR_NAME':'Codex',
                                    'GIT_AUTHOR_EMAIL':'codex@openai.com'}), \
             patch('researchlab.checkpoint.subprocess.check_output',
                   side_effect=['kuruluu\n','151965421+kuruluu@users.noreply.github.com\n']*2):
            before=dict(os.environ)
            for _ in range(2):
                env=autonomous_commit_env()
                self.assertEqual(env['GIT_AUTHOR_NAME'],'kuruluu')
                self.assertEqual(env['GIT_AUTHOR_EMAIL'],'151965421+kuruluu@users.noreply.github.com')
                self.assertEqual(env['GIT_COMMITTER_NAME'],'kuruluu')
                self.assertEqual(env['GIT_COMMITTER_EMAIL'],'151965421+kuruluu@users.noreply.github.com')
                self.assertEqual(dict(os.environ),before)

if __name__=='__main__':unittest.main()
