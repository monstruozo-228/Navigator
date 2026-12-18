
[app]
title = Navigator 6 Floor
package.name = navigator6
package.domain = org.navigator
source.dir = .
source.include_exts = py,json,png,txt
version = 0.1.0
requirements = python3,kivy==2.3.1,charset-normalizer==2.1.1
orientation = landscape
fullscreen = 0

android.accept_sdk_license = True
android.skip_update = False
android.api = 35
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = False
android.private_storage = True
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
