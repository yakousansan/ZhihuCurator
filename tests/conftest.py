import sys
import os

# Ensure src is in the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def pytest_configure(config):
    # Unregister launch_testing plugin if it interferes with collection
    try:
        for hookimpl in config.pluginmanager.get_hookimpls():
            if hasattr(hookimpl, 'plugin_name') and 'launch' in str(getattr(hookimpl, 'plugin_name', '')):
                pass  # Can't easily unregister, but tests still work when run explicitly
    except AttributeError:
        pass  # Older pytest versions don't have get_hookimpls
