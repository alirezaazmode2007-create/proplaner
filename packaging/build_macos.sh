#!/bin/bash
# ساخت نسخه نصب‌پذیر macOS: dist/پلنر حرفه‌ای.app و dist/پلنر حرفه‌ای.dmg
# داده‌های شخصی (پوشه data/) داخل بسته قرار داده نمی‌شوند.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PARENT="$(cd "$ROOT/.." && pwd)"
APP_NAME="پلنر حرفه‌ای"
BUNDLE_ID="ir.alireza.plannerpro"
VERSION="1.0.0"
BUILD_DIR="$ROOT/build"
DIST_DIR="$ROOT/dist"
WORK_DIR="$BUILD_DIR/pyinstaller"
SPEC_DIR="$BUILD_DIR/spec"
APP_PATH="$DIST_DIR/$APP_NAME.app"
DMG_PATH="$DIST_DIR/$APP_NAME.dmg"

if [ -x "$ROOT/venv/bin/python" ]; then
    PY="$ROOT/venv/bin/python"
elif [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
else
    PY="${PYTHON:-python3}"
fi

if ! "$PY" -c "import PyQt6" >/dev/null 2>&1; then
    echo "PyQt6 نصب نیست. اول این را اجرا کن: $PY -m pip install -r \"$ROOT/requirements.txt\"" >&2
    exit 1
fi
if ! "$PY" -c "import PyInstaller, PIL" >/dev/null 2>&1; then
    echo "در حال نصب ابزارهای ساخت از requirements-build.txt..."
    "$PY" -m pip install -r "$ROOT/requirements-build.txt"
fi

# ۱) ساخت آیکون icns از icon.PNG پروژه
"$PY" "$SCRIPT_DIR/make_icon.py"

# ۲) ساخت .app (onedir + windowed؛ سازگار با مک arm64 همین دستگاه)
rm -rf "$APP_PATH" "$WORK_DIR" "$SPEC_DIR"
mkdir -p "$WORK_DIR" "$SPEC_DIR" "$DIST_DIR"
"$PY" -m PyInstaller \
    --noconfirm --clean --windowed --onedir \
    --name "$APP_NAME" \
    --icon "$ROOT/assets/icon.icns" \
    --osx-bundle-identifier "$BUNDLE_ID" \
    --paths "$PARENT" \
    --add-data "$ROOT/assets:assets" \
    --distpath "$DIST_DIR" \
    --workpath "$WORK_DIR" \
    --specpath "$SPEC_DIR" \
    "$SCRIPT_DIR/entry.py"
# پوشه خام onedir کنار .app لازم نیست
rm -rf "$DIST_DIR/$APP_NAME"

# ۳) تکمیل Info.plist (نام نمایشی فارسی، نسخه، دسته‌بندی)
"$PY" - "$APP_PATH/Contents/Info.plist" "$APP_NAME" "$BUNDLE_ID" "$VERSION" <<'PY'
import plistlib
import sys

path, app_name, bundle_id, version = sys.argv[1:5]
with open(path, "rb") as f:
    info = plistlib.load(f)
info.update({
    "CFBundleDisplayName": app_name,
    "CFBundleName": app_name,
    "CFBundleIdentifier": bundle_id,
    "CFBundleShortVersionString": version,
    "CFBundleVersion": "1",
    "LSApplicationCategoryType": "public.app-category.productivity",
    "LSMinimumSystemVersion": "13.0",
    "NSHighResolutionCapable": True,
})
with open(path, "wb") as f:
    plistlib.dump(info, f)
PY

# ۴) امضای ad-hoc معتبر برای اجرا روی همین مک
codesign --force --deep --sign - "$APP_PATH" >/dev/null
codesign --verify --deep --strict "$APP_PATH"

# ۵) ساخت DMG نصب (drag & drop به Applications)
STAGE_DIR="$BUILD_DIR/dmg_stage"
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"
cp -R "$APP_PATH" "$STAGE_DIR/"
ln -s /Applications "$STAGE_DIR/Applications"
rm -f "$DMG_PATH"
hdiutil create -volname "$APP_NAME" -srcfolder "$STAGE_DIR" -ov -format UDZO "$DMG_PATH" >/dev/null

echo "✅ .app ساخته شد: $APP_PATH"
echo "✅ DMG نصب ساخته شد: $DMG_PATH"
