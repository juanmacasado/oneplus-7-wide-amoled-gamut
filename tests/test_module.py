# SPDX-FileCopyrightText: 2026 juanmacasado
# SPDX-License-Identifier: GPL-3.0-or-later
"""Safety regressions for installer gates and reproducible packaging."""
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STOCK = 'e560a2af35908d40e6f564f2f72bb315ddd3bd3cc3da13fca49c2bcdc3ce40e5'
PAYLOAD = '277edf431056e91a8dbf69582b4dd788abe13958b9222deb21247254dcfeeb3f'

# The root managers run the scripts with BusyBox ash; `sh` on Android is mksh.
SHELL = shlex.split(os.environ.get('TEST_SHELL', 'sh'))


class ModuleTests(unittest.TestCase):
    def shell(self, script, **env):
        return subprocess.run([*SHELL, '-c', script], text=True, capture_output=True,
                              stdin=subprocess.DEVNULL,
                              env={**os.environ, **env}, check=False)

    def test_service_not_found_is_rejected(self):
        common = str(ROOT / 'module/common.sh')
        for output, expected in [('Service x: found', 0),
                                 ('Service x: not found', 1),
                                 ('Service x does not exist', 1)]:
            result = self.shell(f'. "{common}"; service() {{ echo "$REPLY"; }}; service_ready',
                                REPLY=output)
            self.assertEqual(result.returncode, expected)

    def test_panel_state_is_distinct_from_sf_color_mode(self):
        result = self.shell(f'''. "{ROOT / 'module/common.sh'}"
            dumpsys() {{ printf '%s\\n' 'Current color mode: ColorMode::SRGB (7)' 'Current Color Mode: advance_native'; }}
            read_qdcm''')
        self.assertEqual(result.stdout.strip(), 'advance_native')

    def test_binder_exception_is_rejected(self):
        for reply, expected in [("Result: Parcel(\t00000000    '....')", 0),
                                ('Result: Parcel( ffffffff )', 1),
                                ('service: Service does not exist', 1)]:
            result = self.shell(f'. "{ROOT / "module/common.sh"}"; mode_succeeded "$REPLY"',
                                REPLY=reply)
            self.assertEqual(result.returncode, expected)

    def props(self):
        return dict(line.split('=', 1) for line in
                    (ROOT / 'module/module.prop').read_text().splitlines())

    def test_one_version_everywhere(self):
        props = self.props()
        version = props['version']
        for script in (ROOT / 'module').glob('*.sh'):
            self.assertNotRegex(script.read_text(), r'\d+\.\d+\.\d+(-rc\d+)?\b', script.name)
        self.assertIn(f'version: "{version}"', (ROOT / 'CITATION.cff').read_text())
        self.assertRegex((ROOT / 'CHANGELOG.md').read_text(), rf'(?m)^## {re.escape(version)} ')

    def test_update_file_matches_the_module(self):
        props = self.props()
        version = props['version']
        repository = 'juanmacasado/oneplus-7-wide-amoled-gamut'
        raw = f'https://raw.githubusercontent.com/{repository}'
        self.assertEqual(props['updateJson'], f'{raw}/main/update.json')
        self.assertEqual(json.loads((ROOT / 'update.json').read_text()), {
            'version': version, 'versionCode': int(props['versionCode']),
            'zipUrl': f'https://github.com/{repository}/releases/download/v{version}/'
                      f'OnePlus-7-Wide-AMOLED-Gamut-LineageOS-v{version}.zip',
            'changelog': f'{raw}/v{version}/CHANGELOG.md'})

    def run_script(self, name, ticks=None, mode='4', seed='3', **env):
        """Run a module script against a simulated HAL, panel and clock.

        `ticks` maps the number of a sleep to the shell code run during it.
        """
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stage = root / 'module'
            shutil.copytree(ROOT / 'module', stage)
            for item, value in [('mode', mode), ('seed', seed), ('calls', '')]:
                (root / item).write_text(value)
            for number, code in (ticks or {}).items():
                (root / f'tick{number}').write_text(code)
            (stage / 'common.sh').rename(stage / 'real.sh')
            (stage / 'common.sh').write_text(f'''
                . "$MODDIR/real.sh"
                R={shlex.quote(str(root))}
                MODE_FILE=$R/mode; SEED_NODE=$R/seed; TICK=0
                [ -z "$PRELOAD_NO_SERVICE" ] || touch "$R/no-service"
                sleep() {{
                  TICK=$((TICK + 1))
                  [ ! -f "$R/tick$TICK" ] || . "$R/tick$TICK"
                  [ "$TICK" -lt 60 ] || {{ echo STILL_RUNNING; exit 77; }}
                }}
                getprop() {{ echo 1; }}
                sha256sum() {{ echo "${{HASH_OVERRIDE:-$PAYLOAD_HASH}}  $1"; }}
                dumpsys() {{ echo "Current Color Mode: ${{QDCM_OVERRIDE:-$(expected_qdcm "$(cat "$R/mode")")}}"; }}
                service() {{
                  case "$1" in
                    check) [ -f "$R/no-service" ] && echo 'Service x: not found' || echo 'Service x: found' ;;
                    call)
                      [ "$3" = 4 ] || return 0
                      echo "$5,$7" >> "$R/calls"
                      if [ -f "$R/no-service" ]; then echo 'service: does not exist'; return 0; fi
                      [ -f "$R/stuck" ] || expected_seed "$5" > "$R/seed"
                      [ "$7" = 0 ] || printf %s "$5" > "$R/mode"
                      echo "Result: Parcel(00000000 '....')" ;;
                  esac
                }}
            ''')
            result = subprocess.run([*SHELL, str(stage / name)], text=True, capture_output=True,
                                    stdin=subprocess.DEVNULL, timeout=30,
                                    env={**os.environ, **env}, check=False)
            log = stage / 'display-modes.log'
            return {'code': result.returncode, 'out': result.stdout + result.stderr,
                    'log': log.read_text() if log.exists() else '',
                    'mode': (root / 'mode').read_text(), 'seed': (root / 'seed').read_text().strip(),
                    'calls': (root / 'calls').read_text().split(),
                    'disabled': (stage / 'disable').exists()}

    # In these tests sleep 1 is the boot check, and the monitor starts after it.
    OFF = 'touch "$MODDIR/disable"'

    def test_monitor_survives_blank_mode(self):
        run = self.run_script('service.sh', {2: ': > "$R/mode"', 3: 'printf 4 > "$R/mode"',
                                             4: 'echo 0 > "$R/seed"', 8: self.OFF})
        self.assertEqual(run['code'], 0, run['out'] + run['log'])
        self.assertIn("Unknown persisted mode ''; waiting", run['log'])
        self.assertIn('repair mode=4 seed=0->3', run['log'])
        self.assertEqual(run['calls'], ['4,0', '4,0', '1,1'])

    def test_monitor_never_writes_an_unknown_mode(self):
        run = self.run_script('service.sh', {2: 'printf 9 > "$R/mode"; echo 0 > "$R/seed"', 30: self.OFF})
        self.assertEqual(run['calls'], ['4,0', '1,1'], run['log'])
        self.assertEqual(run['log'].count('Unknown persisted mode'), 1)

    def test_boot_waits_for_a_readable_mode(self):
        run = self.run_script('service.sh', {1: 'printf 4 > "$R/mode"', 5: self.OFF}, mode='')
        self.assertIn('boot profile verified', run['log'])
        self.assertEqual(run['calls'], ['4,0', '1,1'])

    def test_monitor_does_not_undo_a_profile_change(self):
        # The HAL writes the seed first and the mode later.
        run = self.run_script('service.sh', {2: 'echo 1 > "$R/seed"', 3: 'printf 1 > "$R/mode"', 6: self.OFF})
        self.assertEqual(run['calls'], ['4,0', '1,1'], run['log'])

    def test_monitor_tolerates_a_restart_of_the_service(self):
        run = self.run_script('service.sh', {2: 'touch "$R/no-service"; echo 0 > "$R/seed"',
                                             5: 'rm "$R/no-service"', 12: self.OFF})
        self.assertEqual(run['code'], 0, run['log'])
        self.assertIn('service unavailable', run['log'])
        self.assertIn('repair mode=4 seed=0->3', run['log'])

    def test_monitor_stops_after_repeated_failures(self):
        run = self.run_script('service.sh', {2: 'touch "$R/stuck"; echo 0 > "$R/seed"'})
        self.assertEqual(run['code'], 1, run['log'])
        self.assertEqual(run['log'].count('repair mode='), 3)
        self.assertIn('Repeated repair failure; stopping', run['log'])

    def test_boot_gates(self):
        run = self.run_script('service.sh', HASH_OVERRIDE='stock')
        self.assertEqual((run['code'], run['calls']), (1, []))
        run = self.run_script('service.sh', QDCM_OVERRIDE='SRGB')
        self.assertEqual((run['code'], len(run['calls'])), (1, 3))
        self.assertIn('Profile verification failed', run['log'])

    def test_disable(self):
        run = self.run_script('disable.sh')
        self.assertEqual((run['code'], run['mode'], run['disabled']), (0, '1', True), run['out'])
        self.assertEqual(run['calls'], ['1,1'])

    def test_disable_and_uninstall_without_the_service(self):
        missing = {'PRELOAD_NO_SERVICE': '1'}
        run = self.run_script('disable.sh', **missing)
        self.assertEqual((run['code'], run['mode'], run['disabled']), (1, '4', False), run['out'])
        run = self.run_script('uninstall.sh', **missing)
        self.assertEqual(run['mode'], '1')

    def test_uninstall(self):
        run = self.run_script('uninstall.sh')
        self.assertEqual((run['mode'], run['calls']), ('1', ['1,1']))

    def test_action_only_reads(self):
        run = self.run_script('action.sh')
        self.assertEqual((run['code'], run['mode'], run['seed'], run['calls']), (0, '4', '3', []))
        self.assertIn('Persisted mode: 4', run['out'])
        self.assertIn('Panel QDCM: advance_native (expected advance_native)', run['out'])

    def test_installer_gates_before_backups(self):
        cases = [({}, True), ({'SDK': '36'}, True),
                 ({'INFINITY': '4.3'}, True), ({'INFINITY': '4.4'}, True),
                 ({'INFINITY': '', 'HAL_HASH': 'different-lineage-build'}, True),
                 ({'SDK': '38'}, False), ({'SDK': 'bad'}, False),
                 ({'MODEL': 'OnePlus7Pro'}, False), ({'PAGES': '16384'}, False),
                 ({'MOCK_PAYLOAD_HASH': 'corrupt'}, False),
                 ({'SERVICE_REPLY': 'Service x: not found'}, False),
                 ({'MISSING_COMPANION': 'IAntiFlicker'}, False),
                 ({'VERSION_REPLY': 'invalid'}, False), ({'HASH_REPLY': 'invalid'}, False),
                 ({'EXTRA_INTERFACE': '1'}, False), ({'FEATURE': 'missing'}, False),
                 ({'PANEL': 'missing'}, False), ({'NAMESPACE': 'missing'}, False),
                 ({'SEED': '999'}, False), ({'MODES': 'custom'}, False),
                 ({'MODES': 'five'}, False),
                 ({'MODES': 'five', 'HAL_HASH': PAYLOAD}, True),
                 ({'LINK_STATUS': '1'}, False), ({'BOOTMODE': 'false'}, False)]
        for override, accept in cases:
            with self.subTest(override=override), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                stage = root / 'module'
                shutil.copytree(ROOT / 'module', stage)
                target = root / 'stock-hal'
                seed = root / 'seed'
                mode = root / 'mode'
                panel = root / 'panel'
                seed.write_text(override.get('SEED', '0'))
                mode.write_text('0')
                panel.touch()
                target.write_text(' '.join(['vendor.lineage.livedisplay-V1-ndk.so',
                    'IDisplayModes', '/dev/oplus_display', str(mode), 'DisplayModesService',
                    'Natural', 'Cinematic', 'Brilliant', 'IAntiFlicker',
                    'IPictureAdjustment', 'ISunlightEnhancement']))
                payload = stage / 'system/vendor/bin/hw/vendor.lineage.livedisplay-service.oplus'
                payload.parent.mkdir(parents=True)
                payload.write_bytes(b'payload')
                common = (stage / 'common.sh').read_text()
                for key, value in [('BIN', target), ('SEED_NODE', seed), ('MODE_FILE', mode)]:
                    common = '\n'.join(f'{key}={value}' if line.startswith(key + '=') else line
                                       for line in common.split('\n'))
                (stage / 'common.sh').write_text(common)
                config = root / 'linker-config.txt'
                config.write_text('dir.vendor = /data/local/tests/vendor\n'
                                  if override.get('NAMESPACE') != 'missing' else 'dir.system = /data\n')
                installer = (stage / 'customize.sh').read_text()
                installer = installer.replace('/linkerconfig/ld.config.txt', str(config))
                installer = installer.replace('[ -e /dev/oplus_display ]', f'[ -e {panel} ]')
                installer = installer.replace('/system/bin/linker64 --list', 'fake_linker')
                installer = installer.replace('LINKER_ROOT=/data/local/tests/vendor',
                                              f'LINKER_ROOT={root / "vendor-test"}')
                installer = installer.replace('/data/adb/oneplus7-gamut-backups', str(root / 'backups'))
                installer = installer.replace('/data/adb/modules/oneplus7_extended_display_modes', str(root / 'previous'))
                (stage / 'customize.sh').write_text(installer)
                wrapper = '''
                  ui_print() { echo "$*"; }; abort() { echo "$*"; exit 99; }
                  id() { echo 0; }; getconf() { echo "$PAGES"; }
                  getprop() { case "$1" in
                    ro.product.device|ro.product.vendor.device|ro.product.model|ro.infinity.device) echo "$MODEL" ;;
                    ro.build.version.sdk) echo "$SDK" ;;
                    ro.infinity.version) echo "$INFINITY" ;; esac; }
                  timeout() { shift; "$@"; }
                  pm() { [ "$FEATURE" != missing ] && echo feature:org.lineageos.livedisplay; }
                  dumpsys() {
                    [ "$PANEL" != missing ] && cat "$FIXTURES/panel-modes.txt"
                  }
                  service() {
                    case "$1" in
                      check)
                        case "$2" in *"$MISSING_COMPANION"/default) echo 'Service x: not found'; return ;; esac
                        echo "$SERVICE_REPLY" ;;
                      list)
                        for name in IDisplayModes IAntiFlicker IPictureAdjustment ISunlightEnhancement; do
                          echo "1 vendor.lineage.livedisplay.$name/default: []"
                        done
                        [ "$EXTRA_INTERFACE" != 1 ] || echo '5 vendor.lineage.livedisplay.IAdaptiveBacklight/default: []'
                        return 0 ;;
                      call)
                        case "$3" in
                          16777215)
                            if [ "$VERSION_REPLY" = invalid ]; then echo 'service: denied'; else cat "$FIXTURES/version-one.txt"; fi ;;
                          16777214)
                            if [ "$HASH_REPLY" = invalid ]; then echo 'service: denied'; else cat "$FIXTURES/hash-v1.txt"; fi ;;
                          1)
                            case "$MODES" in
                              custom) echo 'service: unrecognized profile map' ;;
                              five) cat "$FIXTURES/modes-five.txt" ;;
                              *) cat "$FIXTURES/modes-four.txt" ;;
                            esac ;;
                        esac ;;
                    esac
                  }
                  fake_linker() { return "$LINK_STATUS"; }
                  sha256sum() { case "$1" in
                    */stock-hal) echo "$HAL_HASH  $1" ;;
                    *) echo "$MOCK_PAYLOAD_HASH  $1" ;; esac; }
                  set_perm() { :; }; set_perm_recursive() { :; }
                  . "$MODPATH/customize.sh"
                '''
                env = {'SDK': '37', 'MODEL': 'guacamoleb', 'PAGES': '4096', 'HAL_HASH': STOCK,
                       'MOCK_PAYLOAD_HASH': PAYLOAD, 'INFINITY': '4.1',
                       'SERVICE_REPLY': 'Service x: found', 'BOOTMODE': 'true', 'ARCH': 'arm64',
                       'LINK_STATUS': '0', 'MODPATH': str(stage),
                       'FIXTURES': str(ROOT / 'tests/fixtures'), 'MISSING_COMPANION': 'none',
                       'FEATURE': 'present', 'PANEL': 'present', 'EXTRA_INTERFACE': '0',
                       'VERSION_REPLY': 'valid', 'HASH_REPLY': 'valid', 'MODES': 'four'}
                result = self.shell(wrapper, **(env | override))
                self.assertEqual(result.returncode == 0, accept, result.stdout + result.stderr)
                self.assertEqual((root / 'backups').exists(), accept)
                self.assertEqual(mode.read_text(), '0')
                if accept:
                    values = env | override
                    tested = values['SDK'] == '37' and values['INFINITY'] in ('4.1', '4.3')
                    info = (stage / 'compatibility.info').read_text().splitlines()
                    self.assertIn(f"module_version={self.props()['version']}", info)
                    self.assertIn(f'rom_tested={str(tested).lower()}', info)
                    self.assertIn(self.props()['version'], result.stdout.splitlines()[0])
                    self.assertEqual('NOT been tested' in result.stdout, not tested)
                if (root / 'vendor-test').exists():
                    self.assertEqual(list((root / 'vendor-test').iterdir()), [])

    def parse(self, operation, reply, allow_five=False):
        return subprocess.run(['awk', '-v', f'operation={operation}', '-v',
                               f'allow_five={str(allow_five).lower()}', '-f',
                               str(ROOT / 'module/parcel.awk')], input=reply,
                              text=True, capture_output=True, check=False)

    def test_actual_profile_parcels(self):
        for name, allow, expected in [('modes-four.txt', False, '4'),
                                      ('modes-five.txt', True, '5')]:
            reply = (ROOT / 'tests/fixtures' / name).read_text()
            result = self.parse('modes', reply, allow)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)
        self.assertNotEqual(self.parse('modes',
            (ROOT / 'tests/fixtures/modes-five.txt').read_text()).returncode, 0)

    def test_frozen_aidl_parcels(self):
        for operation, name, expected in [
            ('version', 'version-one.txt', '1'),
            ('hash', 'hash-v1.txt', '1cf17f6e8d1bc4b3fe962ea0144d00e414201811')]:
            result = self.parse(operation, (ROOT / 'tests/fixtures' / name).read_text())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)
        version_two = (ROOT / 'tests/fixtures/version-one.txt').read_text().replace(
            '00000001', '00000002')
        self.assertNotEqual(self.parse('version', version_two).returncode, 0)

    def test_panel_and_interface_contracts(self):
        common = f'. "{ROOT / "module/compatibility.sh"}"; '
        panel = (ROOT / 'tests/fixtures/panel-modes.txt').read_text()
        self.assertEqual(self.shell(common + 'panel_contract', REPLY=panel).returncode, 1)
        for text, expected in [(panel, 0), (panel.replace('advance_native 2', 'advance_native 9'), 1),
                               ('Current Color Mode: advance_native\n', 1)]:
            result = self.shell(common + 'printf \'%s\' "$REPLY" | panel_contract', REPLY=text)
            self.assertEqual(result.returncode, expected)
        names = ['IDisplayModes', 'IAntiFlicker', 'IPictureAdjustment', 'ISunlightEnhancement']
        services = ''.join(f'{i} vendor.lineage.livedisplay.{name}/default: []\n'
                           for i, name in enumerate(names))
        for text, expected in [(services, 0), ('', 1),
                               (services + '9 vendor.lineage.livedisplay.IAdaptiveBacklight/default: []\n', 1)]:
            result = self.shell(common + 'printf \'%s\' "$REPLY" | standard_interface_set', REPLY=text)
            self.assertEqual(result.returncode, expected)

    def test_unknown_profile_and_malformed_parcels_fail_closed(self):
        reply = (ROOT / 'tests/fixtures/modes-four.txt').read_text()
        variants = [reply.replace('0061004e', '0062004e'),
                    reply.replace('00000018', '00000004', 1),
                    reply.replace('00000004', '00000003', 1),
                    reply.replace('00000000', 'ffffffff', 1),
                    reply.replace('0x00000010:', '0x00000020:', 1),
                    reply + 'unexpected output\n', 'service: denied', 'Result: Parcel(NULL)']
        for candidate in variants:
            self.assertNotEqual(self.parse('modes', candidate).returncode, 0)
        lines = reply.splitlines(keepends=True)
        for index in range(1, len(lines) - 1):
            self.assertNotEqual(self.parse('modes', ''.join(lines[:index] + lines[index+1:])).returncode, 0)

    def test_zip_determinism_and_mount_layout(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / 'repo'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('.git', 'out', '__pycache__'))
            build = ['python3', str(copy / 'scripts/build-module.py')]
            env = {**os.environ, 'SOURCE_DATE_EPOCH': '315532800'}
            subprocess.run(build, env=env, check=True, capture_output=True)
            archive = next((copy / 'out').glob('*.zip'))
            before = archive.read_bytes()
            for path in (copy / 'module').rglob('*'):
                os.utime(path, (1700000000, 1700000000))
                if path.is_file():
                    path.chmod(0o600)
            subprocess.run(build, env=env, check=True, capture_output=True)
            self.assertEqual(before, archive.read_bytes())
            with zipfile.ZipFile(archive) as z:
                name = 'system/vendor/bin/hw/vendor.lineage.livedisplay-service.oplus'
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), PAYLOAD)
                self.assertEqual(z.getinfo(name).external_attr >> 16 & 0o777, 0o755)
                self.assertFalse(any(n.startswith('vendor/') for n in z.namelist()))
                self.assertIn('GNU GENERAL PUBLIC LICENSE', z.read('LICENSE').decode())
                self.assertIn('Apache License', z.read('LICENSES/Apache-2.0.txt').decode())
                self.assertIn('GPL-3.0-or-later', z.read('common.sh').decode())
                self.assertIn('LICENSING.md', z.namelist())
                self.assertIsNone(z.testzip())


if __name__ == '__main__':
    unittest.main()
