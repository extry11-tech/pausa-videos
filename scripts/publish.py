# Commit a finished file (video, contact sheet, voice) to the `renders` branch so it can be downloaded from GitHub.
#   python publish.py <file> <name in branch> [extra files...]
import sys, os, subprocess, shutil, tempfile
src, name, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
repo = os.environ["GITHUB_REPOSITORY"]; tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
url = f"https://x-access-token:{tok}@github.com/{repo}.git" if tok else f"https://github.com/{repo}.git"
d = tempfile.mkdtemp(); run = lambda *a: subprocess.run(a, cwd=d, check=True)
r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "renders", url, d])
if r.returncode != 0:
    run("git", "init", "-q"); run("git", "checkout", "-q", "-b", "renders"); run("git", "remote", "add", "origin", url)
shutil.copy(src, os.path.join(d, name))
for e in extra: shutil.copy(e, os.path.join(d, os.path.basename(e)))
run("git", "-c", "user.name=pausa-shorts", "-c", "user.email=actions@github.com", "add", "-A")
run("git", "-c", "user.name=pausa-shorts", "-c", "user.email=actions@github.com", "commit", "-q", "-m", f"render {name}")
run("git", "push", "-q", "origin", "renders")
print("published", name)
