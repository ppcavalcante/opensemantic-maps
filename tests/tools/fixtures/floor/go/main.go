package main

import (
	"os"
	"os/exec"
)

func main() {
	exec.Command(os.Args[1]).Run() //nolint:gosec // the operator names the command
	//nolint:gosec
	f, _ := os.Open(os.Args[2])
	_ = f
}
