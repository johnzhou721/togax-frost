"""iOS runtime and design compatibility checks."""

import re
from functools import cache

from .uikit import NSBundle, UIDevice


@cache
def system_version():
    device = UIDevice.currentDevice
    return int(str(device.systemVersion).split(".")[0])


@cache
def supports_liquid_glass():
    if system_version() < 26:
        return False
    info = NSBundle.mainBundle.objectForInfoDictionaryKey
    if info("UIDesignRequiresCompatibility"):
        return False
    # An app linked against the older SDK still uses the old design on 26.
    sdk = re.search(r"\d+", str(info("DTSDKName") or ""))
    return sdk is None or int(sdk.group()) >= 26
