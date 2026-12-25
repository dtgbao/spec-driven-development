package main

import (
	"context"
	"log"
	"net/http"
	"os"

	"example.com/invoices/internal/invoice"
	"example.com/invoices/internal/mail"
	"example.com/invoices/internal/queue"
	"github.com/jackc/pgx/v5/pgxpool"
)

func main() {
	ctx := context.Background()
	db, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	jobs := queue.New(100)
	go jobs.Run(ctx)

	invoices := invoice.Handler{Store: invoice.Store{DB: db}, Mail: mail.Sender{Host: os.Getenv("SMTP_HOST")}, Jobs: jobs}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /invoices", invoices.Create)
	mux.HandleFunc("GET /invoices/{id}", invoices.Get)
	log.Fatal(http.ListenAndServe(":8080", mux))
}
