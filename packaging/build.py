import os
import subprocess

try:
    version_git = (
        subprocess.check_output(["git", "describe", "--long"]).decode("utf8").rstrip()
    )
    version = ".".join(version_git.split("-")[:2])
except subprocess.CalledProcessError:
    # There may not be an annotated tagged release yet. Use a normal tag.
    version_git = (
        subprocess.check_output(["git", "describe", "--long", "--tags"])
        .decode("utf8")
        .rstrip()
    )
    version = ".".join(version_git.split("-"))

os.environ["CONDA_FINESSE_GIT_VERSION"] = version_git
os.environ["CONDA_FINESSE_VERSION"] = version

# subprocess.check_call(["conda", "config", "--add", "channels", "gwoptics"])
subprocess.check_call(["conda", "build", "purge"])
# subprocess.check_call(["conda", "build", "--output-folder", "packages", "finesse"])
subprocess.check_call(["conda", "build", "finesse"])
