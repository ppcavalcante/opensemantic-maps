package sample

import (
	"net/http"
	"os/exec"
	"strconv"
)

func allowlist(s string) string {
	if s == "status" || s == "version" {
		return s
	}
	return "status"
}

func vulnerable(w http.ResponseWriter, r *http.Request) {
	cmd := r.URL.Query().Get("cmd")
	// ruleid: cmdi-from-http-request
	exec.Command("sh", "-c", cmd)
}

func vulnerableForm(w http.ResponseWriter, r *http.Request) {
	v := r.FormValue("target")
	// ruleid: cmdi-from-http-request
	exec.Command("ping", v)
}

func sanitized(w http.ResponseWriter, r *http.Request) {
	raw := r.URL.Query().Get("cmd")
	safe := allowlist(raw)
	// ok: cmdi-from-http-request
	exec.Command("myctl", safe)
}

func numericSanitized(w http.ResponseWriter, r *http.Request) {
	raw := r.FormValue("count")
	n, _ := strconv.Atoi(raw)
	// ok: cmdi-from-http-request
	exec.Command("repeat", strconv.Itoa(n))
}

func constantOnly() {
	// ok: cmdi-from-http-request
	exec.Command("ls", "-la")
}
