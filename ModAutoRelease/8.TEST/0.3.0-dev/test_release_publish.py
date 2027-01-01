"""新版本 Release 发布流程测试。"""

from __future__ import annotations

import hashlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from support import SKILL_SOURCE, write_text

SCRIPTS = SKILL_SOURCE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from release_lib import release_publish  # noqa: E402
from release_lib.errors import ReleaseUsageError, ReleaseVerificationError  # noqa: E402


class FakeGitHub:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.release: dict | None = None
        self.assets: dict[int, bytes] = {}
        self.next_asset_id = 100
        self.corrupt_upload = False
        self.corrupt_published_download = False
        self.publish_called = False

    def create_draft_release(self, repo: str, tag: str, commit: str, title: str, body: str) -> dict:
        self.calls.append("create_draft")
        self.release = {
            "id": 42,
            "tag_name": tag,
            "target_commitish": commit,
            "name": title,
            "body": body,
            "draft": True,
            "html_url": f"https://github.com/{repo}/releases/tag/{tag}",
            "assets": [],
        }
        return dict(self.release, assets=[])

    def upload_release_asset(self, repo: str, _release_id: int, zip_path: Path, asset_name: str) -> dict:
        self.calls.append("upload")
        data = Path(zip_path).read_bytes()
        if self.corrupt_upload:
            buffer = io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(data)) as source, zipfile.ZipFile(buffer, "w") as target:
                for info in source.infolist():
                    target.writestr(info, source.read(info))
                target.writestr("TestMod/TestMod.pdb", b"leaked pdb")
            data = buffer.getvalue()
        self.assets[self.next_asset_id] = data
        asset = {
            "id": self.next_asset_id,
            "name": asset_name,
            "size": len(data),
            "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
            "url": f"https://api.github.com/repos/{repo}/releases/assets/{self.next_asset_id}",
        }
        self.next_asset_id += 1
        assert self.release is not None
        self.release["assets"] = [asset]
        return asset

    def get_release(self, _repo: str, _release_id: int) -> dict:
        self.calls.append("get")
        assert self.release is not None
        return dict(self.release, assets=[dict(a) for a in self.release["assets"]])

    def download_release_asset(self, _repo: str, asset_id: int) -> bytes:
        self.calls.append("download")
        data = self.assets[asset_id]
        if self.publish_called and self.corrupt_published_download:
            data = data + b"corrupted"
        return data

    def publish_release(self, _repo: str, _release_id: int) -> dict:
        self.calls.append("publish")
        assert self.release is not None
        self.release["draft"] = False
        self.publish_called = True
        return dict(self.release, assets=[dict(a) for a in self.release["assets"]])

    def delete_release(self, _repo: str, _release_id: int) -> None:
        self.calls.append("delete_release")
        self.release = None


class ReleasePublishTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mod-release-publish-")
        self.root = Path(self._tmp.name)
        self.repo = self.root / "ModRepo"
        self.repo.mkdir()
        self.mod = self.root / "installed" / "TestMod"
        write_text(
            self.mod / "manifest.json",
            '{"id":"TestMod","name":"Test Mod","version":"1.2.3"}\n',
        )
        (self.mod / "TestMod.dll").write_bytes(b"MZ-fake-dll\x00\x01")
        (self.mod / "TestMod.pck").write_bytes(b"GDPC-fake-pck" * 3)
        (self.mod / "TestMod.pdb").write_bytes(b"fake pdb")
        write_text(self.mod / ".sts2-workshop-uploader" / "state.workshop", "local\n")
        self.gh = FakeGitHub()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_publish(self, **kwargs):
        tag_state = kwargs.pop("tag_state", (False, False))
        patches = [
            mock.patch.object(release_publish, "_git_synced_head", return_value=("main", "a" * 40)),
            mock.patch.object(release_publish, "_tag_state", return_value=tag_state),
            mock.patch.object(release_publish, "_create_tag"),
            mock.patch.object(release_publish, "_rollback_tag"),
            mock.patch.object(
                release_publish.github_release,
                "infer_repo_from_git",
                return_value="Rim-World/TestMod",
            ),
            mock.patch.object(
                release_publish.github_release,
                "create_draft_release",
                side_effect=self.gh.create_draft_release,
            ),
            mock.patch.object(
                release_publish.github_release,
                "upload_release_asset",
                side_effect=self.gh.upload_release_asset,
            ),
            mock.patch.object(
                release_publish.github_release,
                "get_release",
                side_effect=self.gh.get_release,
            ),
            mock.patch.object(
                release_publish.github_release,
                "download_release_asset",
                side_effect=self.gh.download_release_asset,
            ),
            mock.patch.object(
                release_publish.github_release,
                "publish_release",
                side_effect=self.gh.publish_release,
            ),
            mock.patch.object(
                release_publish.github_release,
                "delete_release",
                side_effect=self.gh.delete_release,
            ),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        return release_publish.publish_new_release(
            self.repo,
            self.mod,
            notes=kwargs.pop("notes", "测试版本说明"),
            **kwargs,
        )

    def test_publish_creates_draft_verifies_then_publishes(self) -> None:
        result = self.run_publish()
        self.assertEqual(
            self.gh.calls,
            ["create_draft", "upload", "get", "download", "publish", "get", "download"],
        )
        release = self.gh.release
        assert release is not None
        self.assertFalse(release["draft"])
        self.assertEqual(release["tag_name"], "v1.2.3")
        self.assertEqual(release["target_commitish"], "a" * 40)
        self.assertEqual(release["name"], "Test Mod 1.2.3")
        self.assertEqual(release["body"], "测试版本说明")
        asset = release["assets"][0]
        self.assertEqual(asset["name"], "TestMod.v1.2.3.zip")
        data = self.gh.assets[asset["id"]]
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            self.assertEqual(
                sorted(zf.namelist()),
                ["TestMod/TestMod.dll", "TestMod/TestMod.pck", "TestMod/manifest.json"],
            )
        self.assertEqual(result.tag, "v1.2.3")
        self.assertEqual(result.asset_name, "TestMod.v1.2.3.zip")
        self.assertEqual(result.asset_bytes, len(data))
        self.assertEqual(result.file_count, 3)
        self.assertEqual(result.excluded_pdb, 1)
        self.assertIn("发布前草稿核对与发布后回读均通过", result.render())

    def test_existing_local_tag_is_rejected_without_remote_write(self) -> None:
        with self.assertRaises(ReleaseUsageError) as ctx:
            self.run_publish(tag_state=(True, False))
        self.assertIn("标签已存在", str(ctx.exception))
        self.assertEqual(self.gh.calls, [])

    def test_existing_remote_tag_is_rejected_without_remote_write(self) -> None:
        with self.assertRaises(ReleaseUsageError) as ctx:
            self.run_publish(tag_state=(False, True))
        self.assertIn("标签已存在", str(ctx.exception))
        self.assertEqual(self.gh.calls, [])

    def test_draft_verification_failure_rolls_back_release_and_tag(self) -> None:
        self.gh.corrupt_upload = True
        with self.assertRaises(ReleaseVerificationError) as ctx:
            self.run_publish()
        self.assertIn("草稿前核对", str(ctx.exception))
        self.assertIn("delete_release", self.gh.calls)
        self.assertNotIn("publish", self.gh.calls)
        self.assertIsNone(self.gh.release)

    def test_post_publish_verification_failure_is_not_rolled_back(self) -> None:
        self.gh.corrupt_published_download = True
        with self.assertRaises(ReleaseVerificationError):
            self.run_publish()
        self.assertIn("publish", self.gh.calls)
        self.assertNotIn("delete_release", self.gh.calls)
        self.assertIsNotNone(self.gh.release)

    def test_missing_manifest_is_usage_error(self) -> None:
        (self.mod / "manifest.json").unlink()
        with self.assertRaises(ReleaseUsageError) as ctx:
            release_publish.read_installed_manifest(self.mod)
        self.assertIn("清单", str(ctx.exception))

    def test_notes_and_notes_file_are_mutually_exclusive(self) -> None:
        notes_file = self.root / "notes.md"
        write_text(notes_file, "说明\n")
        with self.assertRaises(ReleaseUsageError):
            self.run_publish(notes="说明", notes_file=notes_file)


if __name__ == "__main__":
    unittest.main()
