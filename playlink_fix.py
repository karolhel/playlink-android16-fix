#!/usr/bin/env python3
"""
playlink_fix.py - fix PlayStation PlayLink companion apps crashing on Android 16
("Knowledge is Power" / "Wiedza to potęga" and "Knowledge is Power: Decades" /
"Wiedza to potęga: Dekady").

The apps are built with Unity 2017. At start-up the Unity engine (libunity.so)
binds to the Google Play services advertising-ID service through a Java proxy.
Android 16 added a new default method to android.content.ServiceConnection,
which that old proxy cannot dispatch, so the app dies with:

  java.lang.NoSuchMethodError: ... ServiceConnection.onServiceConnected(
      ComponentName, IBinder, IBinderSession)

This script changes the service action string inside libunity.so to one that
does not exist (same length), so the bind silently fails, the callback never
runs and the game starts normally. Nothing else is changed. The game does not
need the advertising ID.

Works only on an APK YOU already have (pulled from your own phone). This
repository does not contain or distribute any Sony files.

Usage:
  python3 playlink_fix.py --adb com.playstation.knowledge      # pull, patch, reinstall
  python3 playlink_fix.py --adb com.playstation.kipdecades
  python3 playlink_fix.py input.apk                            # just make input-fixed.apk

Requires: Android SDK build-tools (zipalign, apksigner) and a JDK (keytool)
on PATH; platform-tools (adb) for --adb mode.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

OLD = b"com.google.android.gms.ads.identifier.service.START"
NEW = b"com.google.android.gms.ads.identifier.service.XNONE"
assert len(OLD) == len(NEW)

KEYSTORE = os.path.join(os.path.expanduser("~"), ".playlink-fix.keystore")
KS_PASS = "playlinkfix"
KS_ALIAS = "playlinkfix"


def need(tool):
    path = shutil.which(tool)
    if not path:
        sys.exit(f"ERROR: '{tool}' not found on PATH (see README).")
    return path


def run(cmd, **kw):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=True, **kw)


def patch_apk(src, dst):
    """Copy the APK, patching libunity.so and dropping the old signature."""
    count = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w") as zo:
        for item in zi.infolist():
            name = item.filename
            if name.startswith("META-INF/") and name.upper().endswith(
                (".SF", ".RSA", ".DSA", ".EC", ".MF")
            ):
                continue  # old signature, will be re-signed
            data = zi.read(item)
            if name.endswith("libunity.so") and OLD in data:
                count += data.count(OLD)
                data = data.replace(OLD, NEW)
            zo.writestr(item, data, compress_type=item.compress_type)
    return count


def ensure_keystore():
    if os.path.exists(KEYSTORE):
        return
    need("keytool")
    run([
        "keytool", "-genkeypair", "-keystore", KEYSTORE, "-storepass", KS_PASS,
        "-keypass", KS_PASS, "-alias", KS_ALIAS, "-keyalg", "RSA",
        "-keysize", "2048", "-validity", "10000",
        "-dname", "CN=playlink-fix local key",
    ])


def sign(unsigned, out):
    need("zipalign")
    need("apksigner")
    ensure_keystore()
    aligned = unsigned + ".aligned"
    run(["zipalign", "-f", "-p", "4", unsigned, aligned])
    run(["apksigner", "sign", "--ks", KEYSTORE, "--ks-pass", f"pass:{KS_PASS}",
         "--ks-key-alias", KS_ALIAS, "--out", out, aligned])
    run(["apksigner", "verify", out])
    os.remove(aligned)


def fix_file(src, out):
    with tempfile.TemporaryDirectory() as tmp:
        unsigned = os.path.join(tmp, "unsigned.apk")
        n = patch_apk(src, unsigned)
        if n == 0:
            sys.exit("ERROR: pattern not found in libunity.so - this APK is "
                     "either already fixed or not affected/supported.")
        print(f"Patched {n} occurrence(s) in libunity.so")
        sign(unsigned, out)
    print(f"OK -> {out}")


def adb(serial, *args, capture=False):
    cmd = [need("adb")] + (["-s", serial] if serial else []) + list(args)
    if capture:
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return run(cmd)


def fix_on_phone(pkg, serial):
    paths = [l.split(":", 1)[1].strip() for l in
             adb(serial, "shell", "pm", "path", "--user", "0", pkg,
                 capture=True).splitlines() if l.startswith("package:")]
    if not paths:
        sys.exit(f"ERROR: {pkg} is not installed on the phone.")
    if len(paths) > 1:
        sys.exit("ERROR: split APK install - not supported by this script.")
    workdir = os.path.abspath(f"{pkg}-work")
    os.makedirs(workdir, exist_ok=True)
    orig = os.path.join(workdir, f"{pkg}-original.apk")
    fixed = os.path.join(workdir, f"{pkg}-fixed.apk")
    adb(serial, "pull", paths[0], orig)
    fix_file(orig, fixed)  # build first, uninstall only when the fix is ready
    print(f"Original kept at {orig} (reinstall it with 'adb install' to undo).")
    adb(serial, "uninstall", "--user", "0", pkg)
    try:
        adb(serial, "install", "--user", "0", fixed)
    except subprocess.CalledProcessError:
        print("Install was blocked (often Play Protect 'verification failure'). "
              "Retrying once with ADB install verification temporarily off...")
        adb(serial, "shell", "settings", "put", "global",
            "verifier_verify_adb_installs", "0")
        try:
            adb(serial, "install", "--user", "0", fixed)
        finally:
            adb(serial, "shell", "settings", "delete", "global",
                "verifier_verify_adb_installs")
    print(f"Done: {pkg} reinstalled with the fix.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apk", nargs="?", help="APK file to patch (offline mode)")
    ap.add_argument("--adb", metavar="PACKAGE",
                    help="pull PACKAGE from the connected phone, patch and reinstall")
    ap.add_argument("-s", "--serial", help="adb device serial (ip:port)")
    ap.add_argument("-o", "--out", help="output APK (offline mode)")
    a = ap.parse_args()
    if a.adb:
        fix_on_phone(a.adb, a.serial)
    elif a.apk:
        fix_file(a.apk, a.out or os.path.splitext(a.apk)[0] + "-fixed.apk")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
