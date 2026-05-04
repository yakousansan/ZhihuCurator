import pluggy

# Workaround: register the hook that launch_testing_ros expects
# from launch_testing, to prevent PluginValidationError
hookspec = pluggy.HookspecMarker("pytest")
hookimpl = pluggy.HookimplMarker("pytest")


@hookspec
def pytest_launch_collect_makemodule(path, parent):
    """Hook spec for launch_testing module collection."""
