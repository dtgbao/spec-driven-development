package count

import (
	"io/ioutil"
	"strings"
)

// Levels is the output order. Scripts read the output by line, so the order never changes.
var Levels = []string{"ERROR", "WARN", "INFO"}

// File counts the lines of each level.
func File(path string) (map[string]int, error) {
	data, err := ioutil.ReadFile(path)
	if err != nil {
		return nil, err
	}
	counts := map[string]int{}
	for _, line := range strings.Split(string(data), "\n") {
		for _, level := range Levels {
			if strings.HasPrefix(line, level) {
				counts[level]++
			}
		}
	}
	return counts, nil
}
