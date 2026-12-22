#!/bin/bash
# Build, sign, notarize and publish a Glide for Mac release to GitHub, with a
# Sparkle appcast so installed copies update themselves.
#
#   Tools/release.sh            # uses MARKETING_VERSION from the project
#
# Needs, on the release Mac:
#   - Developer ID Application certificate for team 9QP4FT89XV in the keychain
#   - notarytool profile "glide-notary" (xcrun notarytool store-credentials)
#   - Sparkle EdDSA private key in the keychain under account "d4mr-glide"
#   - gh signed in with push access to d4mr/glide
#   - uv (the disk image is laid out by `uvx dmgbuild`)
# Bump MARKETING_VERSION and CURRENT_PROJECT_VERSION before running: Sparkle
# compares CFBundleVersion.
set -euo pipefail

TEAM=9QP4FT89XV
NOTARY_PROFILE=glide-notary
SPARKLE_ACCOUNT=d4mr-glide
REPO=d4mr/glide

ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=${GLIDE_RELEASE_DIR:-$(mktemp -d -t glide-release)}
mkdir -p "$WORK"
SPM="$WORK/spm"
cd "$ROOT"

if [[ -n $(git status --porcelain) ]]; then
  echo "Commit your changes first." >&2; exit 1
fi

VERSION=$(xcodebuild -project Glide.xcodeproj -target GlideHost -showBuildSettings 2>/dev/null \
  | awk '/ MARKETING_VERSION =/ {print $3; exit}')
BUILD=$(xcodebuild -project Glide.xcodeproj -target GlideHost -showBuildSettings 2>/dev/null \
  | awk '/ CURRENT_PROJECT_VERSION =/ {print $3; exit}')
TAG="v$VERSION"
echo "Releasing Glide $VERSION ($BUILD) from $WORK"

cat > "$WORK/export.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>method</key><string>developer-id</string>
<key>teamID</key><string>$TEAM</string>
<key>signingStyle</key><string>automatic</string>
<key>destination</key><string>export</string>
</dict></plist>
PLIST

xcodebuild archive -project Glide.xcodeproj -scheme GlideHost -configuration Release \
  -archivePath "$WORK/Glide.xcarchive" -clonedSourcePackagesDirPath "$SPM" \
  -allowProvisioningUpdates -quiet
xcodebuild -exportArchive -archivePath "$WORK/Glide.xcarchive" \
  -exportOptionsPlist "$WORK/export.plist" -exportPath "$WORK/export" \
  -allowProvisioningUpdates -quiet
APP="$WORK/export/Glide.app"
SIGNATURE=$(codesign -dvv "$APP" 2>&1)
[[ $SIGNATURE == *"Developer ID Application: "*"($TEAM)"* ]] \
  || { echo "Not signed with the team's Developer ID" >&2; exit 1; }

echo "Notarizing (usually minutes; a new app ID can take an hour)…"
ditto -c -k --keepParent "$APP" "$WORK/notarize.zip"
xcrun notarytool submit "$WORK/notarize.zip" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$APP"
spctl -a -vv "$APP"

DIST="$WORK/dist"; mkdir -p "$DIST"
ZIP="Glide-$VERSION-mac.zip"
ditto -c -k --sequesterRsrc --keepParent "$APP" "$DIST/$ZIP"

# A disk image for people: Glide next to an Applications shortcut, so
# installing is a drag. Signed and notarized on its own. The zip above stays
# for Sparkle.
DMG="Glide-$VERSION.dmg"
# Styled window: background drawn by dmg_background.swift, layout written by
# dmgbuild (no Finder scripting).
BG="$WORK/dmg-background"
xcrun swiftc -O "$ROOT/Tools/dmg_background.swift" -o "$WORK/dmg_background"
"$WORK/dmg_background" "$BG"
tiffutil -cathidpicheck "$BG/background.png" "$BG/background@2x.png" -out "$BG/background.tiff"
rm -f "$WORK/$DMG"
uvx dmgbuild -s "$ROOT/Tools/dmg_settings.py" -D app="$APP" -D background="$BG/background.tiff" \
  "Glide $VERSION" "$WORK/$DMG"
codesign --sign "Developer ID Application: Veloccy Private Limited ($TEAM)" --timestamp "$WORK/$DMG"
xcrun notarytool submit "$WORK/$DMG" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$WORK/$DMG"
# Same image under a fixed name, for glide.d4mr.com/download/mac.
cp "$WORK/$DMG" "$WORK/Glide.dmg"
spctl -a -t open --context context:primary-signature -vv "$WORK/$DMG"

# The appcast points at this release's zip; the app reads it from
# releases/latest/download/appcast.xml.
"$SPM/artifacts/sparkle/Sparkle/bin/generate_appcast" --account "$SPARKLE_ACCOUNT" \
  --download-url-prefix "https://github.com/$REPO/releases/download/$TAG/" \
  --link "https://github.com/$REPO" "$DIST"

git tag -f "$TAG" && git push -f origin "$TAG"
NOTES=${GLIDE_RELEASE_NOTES:-"Glide $VERSION for Mac. Download $DMG, open it and drag Glide to Applications."}
if gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1; then
  gh release upload "$TAG" "$WORK/$DMG" "$WORK/Glide.dmg" "$DIST/$ZIP" "$DIST/appcast.xml" --repo "$REPO" --clobber
else
  gh release create "$TAG" "$WORK/$DMG" "$WORK/Glide.dmg" "$DIST/$ZIP" "$DIST/appcast.xml" --repo "$REPO" \
    --title "Glide $VERSION" --notes "$NOTES" --latest
fi
echo "Released $TAG: https://github.com/$REPO/releases/tag/$TAG"
echo "Artifacts in $DIST"
