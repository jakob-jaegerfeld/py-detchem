import os
import subprocess
from sys import platform
from detchem.lib.custom_uuid import uuid4

def get_darwin_temp_dir() -> str:
    try:
        res = subprocess.check_output(["getconf", "DARWIN_USER_TEMP_DIR"], text=True).strip()
        if res:
            return res
    except Exception:
        pass
    return "/private/tmp"

def create_tmp_path(dir_name: str | None = None) -> str:
    """
    Creates a temp dir in a location that is depending on the operating system.
    If no `dir_name` is passed a uuid4 will be generated.
    :param dir_name: The name of the directory to create. If None, a uuid4 will be generated.
    :return: Path of the created directory
    """
    if dir_name is None:
        dir_name = uuid4()
    elif not isinstance(dir_name,str):
        dir_name = str(dir_name)

    match platform:
        # Linux
        case "linux":
            temp_dir = os.environ.get("TMPDIR", "/var/tmp") # use "/var/tmp" instead of "/tmp" so we dont have to store simulation input and output in RAM
            dir_name = f"{temp_dir}/{dir_name}"
        # Windows
        case "win32":
            user_temp = os.environ.get("USERPROFILE",f"C:\\Users\\{os.environ.get("USERNAME")}")
            temp_dir = os.environ.get(
                "TMP",
                f"{user_temp}\\AppData\\Local\\Temp" # use user level Temp dir, because "C:\Windows\Temp" requires elevated
            )
            dir_name = f"{temp_dir}\\{dir_name}"
        # MACOS
        case "darwin":
            temp_dir = os.environ.get("TMPDIR") or get_darwin_temp_dir()
            dir_name = os.path.join(temp_dir, dir_name)

    return dir_name

def create_temp_dir(dir_name: str | None = None) -> str:
    """
    Creates a temp dir in a location that is depending on the operating system.
    If no `dir_name` is passed a uuid4 will be generated.
    :param dir_name: The name of the directory to create. If None, a uuid4 will be generated.
    :return: Path of the created directory
    """
    dir_name = create_tmp_path(dir_name)

    os.makedirs(dir_name, exist_ok=True)
    return dir_name


if __name__ == "__main__":
    temp_dir = create_temp_dir()
    print(temp_dir)
