"""Exercise the manager patcher only on temporary copies of a supplied binary."""
import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('binary', type=Path)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from patcher.manager import patcher as manager
    from patcher import cli
    from patcher.manager.discovery import get_antigravity_version

    real = args.binary.resolve()
    original_hash = sha256(real)
    real_status = manager.get_status(str(real))[0]
    report = {
        'real_binary': str(real),
        'version': get_antigravity_version(str(real)),
        'real_status': real_status,
        'real_sha256_before': original_hash,
        'real_binary_read_only': True,
    }
    assert real_status in ('unpatched', 'patched'), real_status

    # The actual supplied build is unpatched. Never reconstruct pristine bytes
    # from a patched binary because the original jump displacement is unknown.
    assert real_status == 'unpatched', 'A pristine binary is required for round-trip validation'
    with tempfile.TemporaryDirectory(prefix='manager-validation-', dir=Path(__file__).parent) as temp:
        target = Path(temp) / 'language_server.exe'
        shutil.copy2(real, target)
        before = target.read_bytes()
        assert manager.get_status(str(target))[0] == 'unpatched'
        assert len(list(manager.MANAGER_GATE_X64.sig.finditer(before))) == 1
        assert len(list(manager.MANAGER_GATE_X64.patched.finditer(before))) == 0
        report['initial_copy_status'] = 'unpatched'

        # All confirmations apply only to this temporary copy. Fail rather than
        # invoking the updater or terminating a process on an unexpected error.
        with patch.object(cli, 'confirmed', return_value=True), \
             patch.object(manager, 'terminate_processes', side_effect=AssertionError('Unexpected process termination')), \
             patch.object(manager, 'handle_patch_failure', side_effect=AssertionError('Unexpected patch failure')):
            manager.do_patch_manager(str(target))
            assert manager.get_status(str(target))[0] == 'patched'
            after = target.read_bytes()
            _, offset = manager.MANAGER_GATE_X64.find(before)
            expected = before[:offset] + manager.MANAGER_GATE_X64.fix + before[offset + 6:]
            assert after == expected
            assert len(after) == len(before)
            changed = sum(a != b for a, b in zip(before, after))
            assert changed == 5  # The third byte is 08 in both six-byte sequences.
            assert len(list(manager.MANAGER_GATE_X64.patched.finditer(after))) == 1
            assert len(list(manager.MANAGER_GATE_X64.sig.finditer(after))) == 0
            report.update(patched_status='patched', write_span_bytes=6, differing_bytes=changed)
            manager.do_restore_manager(str(target))
            assert manager.get_status(str(target))[0] == 'unpatched'
            assert sha256(target) == original_hash
            report['restored_status'] = 'unpatched'
            report['restored_byte_identical'] = True

        # Independently write the specified six bytes to a real-binary copy;
        # detection must work without this patcher's backup or metadata.
        independent = Path(temp) / 'independently-patched.exe'
        shutil.copy2(real, independent)
        with independent.open('r+b') as stream:
            stream.seek(offset)
            stream.write(bytes.fromhex('c6 40 08 01 90 90'))
        assert manager.get_status(str(independent))[0] == 'patched'
        assert not Path(str(independent) + manager.BAK_EXT).exists()
        report['independently_patched_copy_status'] = 'patched'

        signatures = {}
        for displacement in (0x88, 0x90):
            signature = bytes.fromhex('80 78 08 00 74 2d 48 8b 94 24') + bytes([displacement]) + bytes.fromhex('00 00 00 48 89 50 60')
            signatures[displacement] = signature
            fixture = Path(temp) / f'supported-{displacement:x}.bin'
            fixture.write_bytes(signature)
            assert manager.get_status(str(fixture))[0] == 'unpatched'
            with patch.object(cli, 'confirmed', return_value=True), \
                 patch.object(manager, 'handle_patch_failure', side_effect=AssertionError('Unexpected patch failure')):
                manager.do_patch_manager(str(fixture))
                assert fixture.read_bytes() == manager.MANAGER_GATE_X64.fix + signature[6:]
                assert manager.get_status(str(fixture))[0] == 'patched'
                manager.do_restore_manager(str(fixture))
                assert fixture.read_bytes() == signature
                assert manager.get_status(str(fixture))[0] == 'unpatched'
        report['supported_disp32_fixture_round_trips'] = ['0x88', '0x90']

        unsupported = bytes.fromhex('80 78 08 00 74 2d 48 8b 94 24 80 00 00 00 48 89 50 60')
        invalid_cases = [('missing', b'unknown build'), ('unsupported-stack-slot', unsupported)]
        for displacement, signature in signatures.items():
            invalid_cases.append((f'duplicate-{displacement:x}', signature + b'\0' + signature))
        invalid_cases.append(('mixed-duplicate', signatures[0x88] + b'\0' + signatures[0x90]))
        for name, data in invalid_cases:
            fixture = Path(temp) / (name + '.bin')
            fixture.write_bytes(data)
            assert manager.get_status(str(fixture))[0] == 'unknown'
            try:
                manager.MANAGER_GATE_X64.find(data)
            except LookupError:
                pass
            else:
                raise AssertionError(name + ' did not fail safely')
            with patch.object(manager, 'handle_patch_failure'):
                manager.do_patch_manager(str(fixture))
            assert fixture.read_bytes() == data
            assert not Path(str(fixture) + manager.BAK_EXT).exists()
        report['missing_and_duplicate_signatures'] = 'refused_without_writing'
        report['unsupported_and_mixed_duplicate_signatures'] = 'refused_without_writing'

    report['real_sha256_after'] = sha256(real)
    assert report['real_sha256_after'] == original_hash
    report['already_patched_real_binary_validation'] = 'unavailable: installed binary is unpatched; independently patched real-binary copy checked instead'
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
