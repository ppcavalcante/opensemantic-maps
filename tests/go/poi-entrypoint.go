// Hand-written fixture: entry points the synthesized fixtures cannot show.
package fixture

// The blank import alone registers /debug/pprof/ on http.DefaultServeMux.
// An import match is reported at the START of the import block, not the spec.
// ruleid: poi-go-entrypoint-http-handler--net_http_pprof-Handler, poi-go-entrypoint-http-handler--expvar-Handler
import (
	_ "expvar"
	"net/http"
	_ "net/http/pprof"
	"net/http/pprof"
)

func routes(mux *http.ServeMux) {
	// Handlers are passed as VALUES, never called.
	// ruleid: poi-go-entrypoint-http-handler--net_http-ServeMux-HandleFunc, poi-go-entrypoint-http-handler--net_http_pprof-Handler
	mux.HandleFunc("/debug/pprof/", pprof.Index)
	// ruleid: poi-go-entrypoint-http-handler--net_http-ServeMux-Handle, poi-go-entrypoint-http-handler--net_http_pprof-Handler
	mux.Handle("/debug/heap", pprof.Handler("heap"))
}
