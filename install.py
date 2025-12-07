
def setup():
    import os
    import platform
    import torchruntime

    from tawaa.launch_util import (
        is_installed,
        run,
        python,
        run_pip,
        pip_rm,
        repo_dir,
        requirements_met,
        script_path,
        dir_repos,
    )

    modules_file = "pip/modules.txt"

    def broken_torch_platforms(torch_platform, os_platform):
        if torch_platform == "xpu" and not os_platform == "Windows":
            torch_platform = "cpu"
        if torch_platform == "mps" and not os_platform == "Darwin":
            torch_platform = "cpu"
        if torch_platform == "rocm5.5": # 25.09.01 - the torch for romc5.5 is too old
            torch_platform = "cpu"
        return (torch_platform, os_platform)

    gpus = torchruntime.device_db.get_gpus()
    if "TORCH_PLATFORM" in os.environ:
        torch_platform = os.environ["TORCH_PLATFORM"]
    else:
        torch_platform = torchruntime.platform_detection.get_torch_platform(gpus)
    os_platform = platform.system()

    # Some platform checks
    torch_platform, os_platform = broken_torch_platforms(torch_platform, os_platform)

    print(f"Torch platform: {os_platform}: {torch_platform}") # Some debug output
    # Run torchruntime install
    cmds = torchruntime.installer.get_install_commands(torch_platform, [])
    cmds = torchruntime.installer.get_pip_commands(cmds)
    torchruntime.installer.run_commands(cmds)
    torchruntime.configure()

    run_pip(f'install -r "{modules_file}"', "required modules")

    try:
        xlc_version = "xllamacpp==0.2.6"
        if not is_installed(xlc_version):
            platform_index = {
                'cu124': 'https://xorbitsai.github.io/xllamacpp/whl/cu124',
                'cu128': 'https://xorbitsai.github.io/xllamacpp/whl/cu128',
                'rocm6.3': 'https://xorbitsai.github.io/xllamacpp/whl/rocm-6.3.4',
                'rocm6.4': 'https://xorbitsai.github.io/xllamacpp/whl/rocm-6.4.1',
                'vulkan': 'https://xorbitsai.github.io/xllamacpp/whl/vulkan',
                'cpu': 'https://pypi.org/simple'
            }
            if torch_platform not in platform_index:
                torch_platform = 'cpu'
            run_pip(f'install {xlc_version} --index-url {platform_index[torch_platform]}', "XLlamacpp")
    except:
        print("WARNING: Failed to install/update llm modules.")


if __name__ == "__main__":
    setup()
