package cmd

import (
	"fmt"

	"example.invalid/tally/internal/count"
	"github.com/spf13/cobra"
)

var root = &cobra.Command{
	Use:   "tally FILE",
	Short: "Count the lines of each level in a log file",
	Args:  cobra.ExactArgs(1),
	RunE: func(c *cobra.Command, args []string) error {
		counts, err := count.File(args[0])
		if err != nil {
			return fmt.Errorf("tally: %w", err)
		}
		for _, level := range count.Levels {
			fmt.Fprintf(c.OutOrStdout(), "%s\t%d\n", level, counts[level])
		}
		return nil
	},
}

// Execute runs the root command. Errors go to stderr, and the exit code is 1.
func Execute() error { return root.Execute() }
