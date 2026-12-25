package invoice

import (
	"context"

	"github.com/jackc/pgx/v5/pgxpool"
)

type Invoice struct {
	ID       int64  `json:"id"`
	Customer string `json:"customer"`
	Email    string `json:"email"`
	Cents    int64  `json:"cents"`
}

type Store struct {
	DB *pgxpool.Pool
}

func (s Store) Add(ctx context.Context, i Invoice) (Invoice, error) {
	const q = `INSERT INTO invoices (customer, email, cents) VALUES ($1, $2, $3) RETURNING id`
	err := s.DB.QueryRow(ctx, q, i.Customer, i.Email, i.Cents).Scan(&i.ID)
	return i, err
}

func (s Store) Get(ctx context.Context, id int64) (Invoice, error) {
	const q = `SELECT id, customer, email, cents FROM invoices WHERE id = $1`
	var i Invoice
	err := s.DB.QueryRow(ctx, q, id).Scan(&i.ID, &i.Customer, &i.Email, &i.Cents)
	return i, err
}
