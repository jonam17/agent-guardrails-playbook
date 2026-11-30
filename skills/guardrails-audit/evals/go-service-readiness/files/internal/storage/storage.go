package storage

import "errors"

func Load(id string) (string, error) {
	if id == "" {
		return "", errors.New("missing id")
	}
	return "order " + id, nil
}
