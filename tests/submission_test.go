package submission_test

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// The fixture keeps Git, just and tbd real. Record calls at the tool boundary.
func TestMain(m *testing.M) {
	name := filepath.Base(os.Args[0])
	switch name {
	case "actionlint", "uv", "uvx", "vp", "bun", "lake", "go":
		log, err := os.OpenFile(os.Getenv("CALLS"), os.O_APPEND|os.O_WRONLY, 0)
		if err != nil {
			panic(err)
		}
		if _, err := log.WriteString(name + " " + strings.Join(os.Args[1:], " ") + "\n"); err != nil {
			panic(err)
		}
		if err := log.Close(); err != nil {
			panic(err)
		}
		if name == os.Getenv("FAIL_TOOL") {
			os.Exit(1)
		}
		return
	}
	os.Exit(m.Run())
}

func write(t *testing.T, path, content string) {
	t.Helper()
	if err := os.MkdirAll(filepath.Dir(path), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, []byte(content), 0o700); err != nil {
		t.Fatal(err)
	}
}

func read(t *testing.T, path string) string {
	t.Helper()
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

func run(t *testing.T, cmd *exec.Cmd) {
	t.Helper()
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v: %v\n%s", cmd.Args, err, out)
	}
}

func repository(t *testing.T) string {
	t.Helper()
	root, err := filepath.Abs("..")
	if err != nil {
		t.Fatal(err)
	}
	t.Chdir(t.TempDir())
	keys, err := exec.Command("git", "rev-parse", "--local-env-vars").Output()
	if err != nil {
		t.Fatal(err)
	}
	for _, key := range strings.Fields(string(keys)) {
		t.Setenv(key, "")
		if err := os.Unsetenv(key); err != nil {
			t.Fatal(err)
		}
	}
	t.Setenv("GIT_CONFIG_GLOBAL", os.DevNull)
	run(t, exec.Command("git", "init", "-q", "-b", "main"))
	run(t, exec.Command("git", "config", "user.name", "Fixture"))
	run(t, exec.Command("git", "config", "user.email", "fixture@example.invalid"))
	for _, path := range []string{"justfile", ".tbd/config.yaml", ".tbd/bin/tbd", ".tbd/tbd.lock"} {
		write(t, path, read(t, filepath.Join(root, path)))
	}
	write(t, "glossary/mod.just", "anchor-check:\n    lake exe claims anchors\ncheck: anchor-check\n    lake build\n")
	write(t, "backend/genai/example.py", "n = 0\n")
	write(t, "frontend/web/example.ts", "export const n = 0;\n")
	run(t, exec.Command("git", "add", "."))
	run(t, exec.Command("git", "commit", "-qm", "test: initialize fixture"))
	run(t, exec.Command("git", "update-ref", "refs/remotes/origin/main", "HEAD"))

	bin := t.TempDir()
	exe, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	for _, tool := range []string{"actionlint", "uv", "uvx", "vp", "bun", "lake", "go"} {
		if err := os.Symlink(exe, filepath.Join(bin, tool)); err != nil {
			t.Fatal(err)
		}
	}
	log := filepath.Join(bin, "calls")
	write(t, log, "")
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	t.Setenv("VP", "vp")
	t.Setenv("CALLS", log)
	t.Setenv("FAIL_TOOL", "")
	return log
}

func local() *exec.Cmd {
	return exec.Command("bash", ".tbd/bin/tbd", "build", "local")
}

func gates(t *testing.T, log string, want int) {
	t.Helper()
	calls := read(t, log)
	for _, step := range []string{"actionlint ", "bun run test", "pytest ", "lake build"} {
		if got := strings.Count(calls, step); got != want {
			t.Fatalf("%q ran %d times, want %d:\n%s", step, got, want, calls)
		}
	}
}

func TestCheckedSubmission(t *testing.T) {
	for _, mode := range []string{"docs", "mixed"} {
		t.Run(mode, func(t *testing.T) {
			log := repository(t)
			write(t, "docs/note.md", "fixture\n")
			if mode == "mixed" {
				write(t, "backend/genai/example.py", "n = 1\n")
			}
			run(t, exec.Command("git", "add", "."))
			run(t, exec.Command("just", "check"))
			run(t, local())
			run(t, exec.Command("git", "commit", "-qm", "test: commit the checked tree"))
			run(t, local())
			gates(t, log, 1)

			write(t, "docs/note.md", "changed\n")
			run(t, exec.Command("git", "add", "docs/note.md"))
			run(t, local())
			gates(t, log, 2)
			run(t, exec.Command("git", "update-ref", "refs/remotes/origin/main", "HEAD"))
			run(t, local())
			gates(t, log, 3)
		})
	}
}

func TestUnknownBaseAndFailedCheck(t *testing.T) {
	log := repository(t)
	run(t, exec.Command("git", "update-ref", "-d", "refs/remotes/origin/main"))
	run(t, local())
	gates(t, log, 1)
	t.Setenv("FAIL_TOOL", "actionlint")
	if err := local().Run(); err == nil {
		t.Fatal("tbd accepted a failed check without a base")
	}
	t.Setenv("FAIL_TOOL", "")
	run(t, exec.Command("git", "update-ref", "refs/remotes/origin/main", "HEAD"))
	run(t, exec.Command("just", "check"))
	t.Setenv("FAIL_TOOL", "actionlint")
	if err := exec.Command("just", "check").Run(); err == nil {
		t.Fatal("expected the explicit check to fail")
	}
	if err := local().Run(); err == nil {
		t.Fatal("a failed check left an earlier success usable")
	}
}
