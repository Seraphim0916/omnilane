"""Locale restoration in a command substitution can crash Homebrew Bash 5.3."""
import os
from pathlib import Path
import subprocess
import unittest

import offline_env  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


class ShellLocaleTests(unittest.TestCase):
    def common(self, command, **locale):
        env = {k: v for k, v in os.environ.items() if k != 'LANG' and not k.startswith('LC_')}
        env.update(locale, OMNILANE_HOME=str(ROOT / 'tests' / 'nonexistent'))
        return subprocess.check_output(
            ['bash', '-eu', '-c', 'source scripts/lib/common.sh; ' + command],
            cwd=ROOT, env=env, text=True).strip()

    def test_implicit_locale_has_explicit_restore_target(self):
        for locale in ({}, dict(LANG='', LC_CTYPE='', LC_ALL='')):
            with self.subTest(locale=locale):
                self.assertEqual(self.common("sh -c 'echo ${LANG-unset}'", **locale), 'C')

    def test_caller_locale_is_not_replaced(self):
        for name, lang in (('LANG', 'en_US.UTF-8'), ('LC_CTYPE', 'C'), ('LC_ALL', 'unset')):
            with self.subTest(name=name):
                self.assertEqual(self.common(f'echo "${{LANG-unset}} ${name}"',
                                             **{name: 'en_US.UTF-8'}), f'{lang} en_US.UTF-8')

    def test_configure_still_detects_mac_language(self):
        for locale in ({}, dict(LC_CTYPE='UTF-8')):
            with self.subTest(locale=locale):
                self.assertEqual(self.common('defaults() { echo zh_TW; }; unset OMNILANE_LANG; '
                                             'source scripts/lib/i18n.sh; echo "$OMNILANE_LANG"',
                                             **locale), 'zh-TW')
