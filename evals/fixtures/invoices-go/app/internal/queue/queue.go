// Package queue runs work after the request that asked for it.
package queue

import (
	"context"
	"log"
)

// Job is one piece of work.
type Job func(ctx context.Context) error

// Queue holds the jobs in memory. One goroutine runs them in order.
type Queue struct {
	jobs chan Job
}

func New(size int) *Queue {
	return &Queue{jobs: make(chan Job, size)}
}

// Add waits if the queue is full.
func (q *Queue) Add(j Job) {
	q.jobs <- j
}

// Run runs each job one time. An error goes only to the log.
func (q *Queue) Run(ctx context.Context) {
	for {
		select {
		case <-ctx.Done():
			return
		case j := <-q.jobs:
			if err := j(ctx); err != nil {
				log.Printf("job failed: %v", err)
			}
		}
	}
}
