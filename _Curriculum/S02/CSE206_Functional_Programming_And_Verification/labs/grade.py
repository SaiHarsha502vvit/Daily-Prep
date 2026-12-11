"""Compile one TypeScript lab submission with its check and execute the result."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--support", action="append", type=Path, default=[])
    args = parser.parse_args()
    if args.checker.suffix not in {".cjs", ".ts"}:
        parser.error("Use a .cjs or .ts checker")
    tsc = shutil.which("tsc.cmd" if os.name == "nt" else "tsc")
    node = shutil.which("node")
    if not tsc or not node:
        parser.error("Install TypeScript and Node.js, and put them on PATH")

    with tempfile.TemporaryDirectory(prefix="b2-fpv-grade-") as directory:
        root = Path(directory).resolve()
        if root.parent != Path(tempfile.gettempdir()).resolve() or not root.name.startswith("b2-fpv-grade-"):
            raise RuntimeError("could not validate the grading directory")
        candidate = root / "candidate.ts"
        checker = root / ("check" + args.checker.suffix)
        shutil.copyfile(args.candidate, candidate)
        shutil.copyfile(args.checker, checker)
        inputs = [candidate.name]
        for module in args.support:
            target = root / module.name
            if module.suffix != ".ts" or target.exists():
                parser.error("Support modules need distinct .ts file names")
            shutil.copyfile(module, target)
            inputs.append(module.name)

        if checker.suffix == ".ts":
            inputs.append(checker.name)
        subprocess.run([
            tsc, "--strict", "--noEmitOnError", "--target", "ES2022",
            "--module", "commonjs", *inputs,
        ], cwd=root, check=True, timeout=30)
        run_file = "check.js" if checker.suffix == ".ts" else checker.name
        result = subprocess.run([node, run_file], cwd=root, check=True, timeout=30,
                                stdout=subprocess.PIPE, encoding="utf-8")
        print(result.stdout, end="")
        if not any(line.startswith("PASS:") for line in result.stdout.splitlines()):
            raise SystemExit("The checker did not reach its last line. Does the submission end the process?")


if __name__ == "__main__":
    main()
