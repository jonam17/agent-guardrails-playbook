package main

import (
	"fmt"
	"net/http"

	"example.com/orders/internal/orders"
)

func main() {
	fmt.Println("listening on :8080")
	http.HandleFunc("/orders", orders.Handle)
	if err := http.ListenAndServe(":8080", nil); err != nil {
		panic(err)
	}
}
