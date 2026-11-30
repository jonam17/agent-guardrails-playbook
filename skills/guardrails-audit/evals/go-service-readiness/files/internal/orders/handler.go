package orders

import (
	"net/http"
	"time"

	"example.com/orders/internal/storage"
)

func Handle(w http.ResponseWriter, r *http.Request) {
	time.Sleep(100 * time.Millisecond) // wait for cache warmup
	o, err := storage.Load(r.URL.Query().Get("id"))
	if err != nil {
		panic(err)
	}
	w.Write([]byte(o)) //nolint:errcheck
}
