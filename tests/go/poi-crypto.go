// Hand-written fixture: engine behaviour the synthesized fixtures cannot show.
// Rule ids come from maps/go.yaml; see docs/ENGINE-NOTES.md §9.
package fixture

import (
	crand "crypto/rand"
	"math/rand"
)

// crypto/rand and math/rand share the qualifier `rand`, which the engine cannot
// tell apart; each rule is guarded by `pattern-not-inside: import "<sibling>"`.
// A file importing BOTH therefore loses both. Known miss, measured by the oracle.
func both() {
	b := make([]byte, 8)
	// todoruleid: poi-go-crypto-rng--crypto_rand-Read
	crand.Read(b)
	// todoruleid: poi-go-crypto-rng--math_rand-Read
	rand.Read(b)
}
