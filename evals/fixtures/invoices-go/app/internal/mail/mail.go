// Package mail sends the messages of the shop.
package mail

import (
	"fmt"
	"net/smtp"
)

type Sender struct {
	Host string
}

func (s Sender) Send(to, subject, body string) error {
	msg := fmt.Sprintf("To: %s\r\nSubject: %s\r\n\r\n%s\r\n", to, subject, body)
	return smtp.SendMail(s.Host, nil, "shop@example.com", []string{to}, []byte(msg))
}

func Invoice(id, cents int64) string {
	return fmt.Sprintf("Invoice %d: %d.%02d EUR", id, cents/100, cents%100)
}
