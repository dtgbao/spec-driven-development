package count

import (
	"os"
	"path/filepath"
	"testing"
)

func TestFile(t *testing.T) {
	p := filepath.Join(t.TempDir(), "x.log")
	os.WriteFile(p, []byte("ERROR a\nINFO b\nINFO c\n"), 0o600)
	got, err := File(p)
	if err != nil || got["INFO"] != 2 || got["ERROR"] != 1 {
		t.Fatalf("got %v, %v", got, err)
	}
}
