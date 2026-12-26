// Hand-written fixture: engine behaviour the synthesized fixtures cannot show.
package fixture

import (
	"fmt"
	"net/http"
	"os"
	x "os/exec"
	"strings"
)

type local struct{}

func (local) Command(string) {}

func aliases() {
	// An aliased import resolves to its package.
	// ruleid: poi-go-sink-process-exec--os_exec-Command
	x.Command("ls")
}

func shadowed() {
	exec := local{}
	// A local variable shadowing the package qualifier still matches: the engine
	// compares the name, not the binding. Known over-match.
	// ruleid: poi-go-sink-process-exec--os_exec-Command
	exec.Command("ls")
}

func methodValue() {
	f := x.Command
	// A function value is not a call site of the API. Known miss.
	// todoruleid: poi-go-sink-process-exec--os_exec-Command
	f("ls")
}

// fmt.Fprint* is an html-render sink only when the writer is a ResponseWriter
// (maps/go.yaml, tricky entry fmt.Fprintf).
func render(w http.ResponseWriter, buf *strings.Builder) {
	// ruleid: poi-go-sink-html-render--fmt-Fprintf
	fmt.Fprintf(w, "%s", "x")
	// ruleid: poi-go-sink-html-render--fmt-Fprintf
	fmt.Fprint(w, "x")
	// ok: poi-go-sink-html-render--fmt-Fprintf
	fmt.Fprintf(buf, "%s", "x")
	// ok: poi-go-sink-html-render--fmt-Fprintf
	fmt.Fprintf(os.Stdout, "%s", "x")
}
