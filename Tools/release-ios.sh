#!/bin/bash
# Archive the iPhone app and upload it to App Store Connect.
#
#   Tools/release-ios.sh
#
# Needs an App Store Connect record for com.d4mr.glide (see
# AppStore/listing.md) and Xcode signed in to team 9QP4FT89XV. Builds from a
# beta Xcode can go to TestFlight but not to the App Store. Bump the
# GlideRemote target's CURRENT_PROJECT_VERSION for every upload.
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=$(mktemp -d -t glide-ios)

if [[ -n $(git status --porcelain) ]]; then
  echo "Commit your changes first." >&2; exit 1
fi

cat > "$WORK/export.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>method</key><string>app-store-connect</string>
<key>destination</key><string>upload</string>
<key>teamID</key><string>9QP4FT89XV</string>
<key>signingStyle</key><string>automatic</string>
<key>manageAppVersionAndBuildNumber</key><false/>
</dict></plist>
PLIST

xcodebuild archive -project Glide.xcodeproj -scheme GlideRemote -configuration Release \
  -destination 'generic/platform=iOS' -archivePath "$WORK/Glide.xcarchive" \
  -allowProvisioningUpdates -quiet
xcodebuild -exportArchive -archivePath "$WORK/Glide.xcarchive" \
  -exportOptionsPlist "$WORK/export.plist" -exportPath "$WORK/export" -allowProvisioningUpdates
echo "Uploaded. It shows up in App Store Connect after Apple processes it."
