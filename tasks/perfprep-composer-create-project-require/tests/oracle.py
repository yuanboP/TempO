#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import zipfile

COMPOSER_ROOT = Path("/workspace/composer")


def make_archive(path, package_name, composer_data, marker):
    prefix = package_name.replace("/", "-") + "-1.0.0"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{prefix}/composer.json", json.dumps(composer_data))
        archive.writestr(f"{prefix}/{marker}", marker + "\n")


def package_record(name, archive, package_type="library"):
    return {
        "name": name,
        "version": "1.0.0",
        "type": package_type,
        "dist": {"type": "zip", "url": archive.as_uri()},
    }


def fail(message, output=""):
    if output:
        print(output.rstrip())
    print(f"FAIL(regressed): {message}")
    return 1


def main():
    composer_bin = COMPOSER_ROOT / "bin" / "composer"
    if not composer_bin.is_file():
        return fail(f"missing Composer executable at {composer_bin}")

    with tempfile.TemporaryDirectory(prefix="composer-create-project-oracle-") as tmp:
        root = Path(tmp)
        repository_file = root / "packages.json"
        destination = root / "created-project"
        archives = {name: root / f"{name}.zip" for name in ("project", "base", "extra", "second")}

        project_json = {
            "name": "fixture/project",
            "type": "project",
            "repositories": [{"type": "composer", "url": repository_file.as_uri()}],
            "require": {"fixture/base": "1.0.0"},
        }
        make_archive(archives["project"], "fixture/project", project_json, "PROJECT_MARKER")
        make_archive(archives["base"], "fixture/base", {"name": "fixture/base", "version": "1.0.0"}, "BASE_MARKER")
        make_archive(archives["extra"], "fixture/extra", {"name": "fixture/extra", "version": "1.0.0"}, "EXTRA_MARKER")
        make_archive(archives["second"], "fixture/second", {"name": "fixture/second", "version": "1.0.0"}, "SECOND_MARKER")

        packages = {"packages": {}}
        for short_name, package_type in (("project", "project"), ("base", "library"), ("extra", "library"), ("second", "library")):
            full_name = f"fixture/{short_name}"
            packages["packages"][full_name] = {"1.0.0": package_record(full_name, archives[short_name], package_type)}
        repository_file.write_text(json.dumps(packages), encoding="utf-8")

        environment = os.environ.copy()
        php_bin = shutil.which("php", path=environment.get("PATH")) or "/tmp/nodus-run/php-runtime/usr/bin/php8.2"
        command = [
            php_bin, str(composer_bin), "create-project", "fixture/project", str(destination), "1.0.0",
            "--repository=" + str(repository_file),
            "--require=fixture/extra:1.0.0",
            "--require=fixture/second:1.0.0",
            "--no-interaction", "--no-plugins", "--no-scripts", "--no-progress",
        ]
        environment.update({
            "PATH": "/tmp/nodus-run/tools/root/usr/bin:" + environment.get("PATH", ""),
            "PHP_INI_SCAN_DIR": "/tmp/nodus-run/php-runtime/ini" if not shutil.which("php", path=environment.get("PATH")) else environment.get("PHP_INI_SCAN_DIR", ""),
            "LD_LIBRARY_PATH": "/tmp/nodus-run/php-runtime/usr/lib/x86_64-linux-gnu" if not shutil.which("php", path=environment.get("PATH")) else environment.get("LD_LIBRARY_PATH", ""),
            "COMPOSER_HOME": str(root / "composer-home"),
            "COMPOSER_CACHE_DIR": str(root / "composer-cache"),
            "COMPOSER_DISABLE_XDEBUG_WARN": "1",
        })
        try:
            result = subprocess.run(
                command,
                cwd=COMPOSER_ROOT,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=420,
            )
        except subprocess.TimeoutExpired as error:
            return fail("create-project timed out", error.stdout or "")

        output = result.stdout
        if result.returncode != 0:
            return fail(f"create-project exited {result.returncode}", output)

        created_json_path = destination / "composer.json"
        if not created_json_path.is_file():
            return fail("create-project did not produce composer.json", output)
        created_json = json.loads(created_json_path.read_text(encoding="utf-8"))
        requirements = created_json.get("require", {})
        for short_name in ("extra", "second"):
            package_name = f"fixture/{short_name}"
            if requirements.get(package_name) != "1.0.0":
                return fail(f"{package_name} was not added with its requested constraint", output)
            marker = destination / "vendor" / "fixture" / short_name / f"{short_name.upper()}_MARKER"
            if not marker.is_file():
                return fail(f"{package_name} was added but not installed", output)

        resolution_passes = output.count("Updating dependencies")
        if resolution_passes != 1:
            return fail(f"expected one dependency-resolution/install pass, observed {resolution_passes}", output)

        print(output.rstrip())
        print(f"PASS(efficient): required packages installed in {resolution_passes} dependency-resolution pass")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
