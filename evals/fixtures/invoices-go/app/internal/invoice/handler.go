package invoice

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"

	"example.com/invoices/internal/mail"
	"example.com/invoices/internal/queue"
	"github.com/jackc/pgx/v5"
)

type Handler struct {
	Store Store
	Mail  mail.Sender
	Jobs  *queue.Queue
}

// Create stores the invoice, then sends it after the answer.
func (h Handler) Create(w http.ResponseWriter, r *http.Request) {
	var i Invoice
	if err := json.NewDecoder(r.Body).Decode(&i); err != nil || i.Customer == "" || i.Email == "" || i.Cents <= 0 {
		http.Error(w, "customer, email and a positive cents are required", http.StatusUnprocessableEntity)
		return
	}
	saved, err := h.Store.Add(r.Context(), i)
	if err != nil {
		http.Error(w, "the invoice was not saved", http.StatusInternalServerError)
		return
	}
	h.Jobs.Add(func(ctx context.Context) error {
		return h.Mail.Send(saved.Email, "Your invoice", mail.Invoice(saved.ID, saved.Cents))
	})
	answer(w, http.StatusCreated, saved)
}

func (h Handler) Get(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.ParseInt(r.PathValue("id"), 10, 64)
	if err != nil {
		http.Error(w, "no such invoice", http.StatusNotFound)
		return
	}
	i, err := h.Store.Get(r.Context(), id)
	if errors.Is(err, pgx.ErrNoRows) {
		http.Error(w, "no such invoice", http.StatusNotFound)
		return
	}
	if err != nil {
		http.Error(w, "the invoice was not read", http.StatusInternalServerError)
		return
	}
	answer(w, http.StatusOK, i)
}

func answer(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}
