// Command posterdata mengukur ulang benchmark dan statistik dataset yang dipakai
// poster tugas besar (poster/data.json):
//
//	go run ./cmd/posterdata > poster/data.json
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"runtime"

	"fifa23-lcs-analyzer/internal/benchmark"
	"fifa23-lcs-analyzer/internal/data"
	"fifa23-lcs-analyzer/internal/lcs"
	"fifa23-lcs-analyzer/internal/population"
	"fifa23-lcs-analyzer/internal/ranking"
)

type pt struct {
	N, L        int
	Sim         float64
	ItMs, RecMs float64
	Cells       float64
	ItMB, RecMB float64
}

func ms(ns int64) float64 { return float64(ns) / 1e6 }

func main() {
	ds, err := data.LoadFile("dataset/raw/FIFA23_official_data.csv")
	if err != nil {
		panic(err)
	}
	out := map[string]any{}
	s := ds.Summary()
	out["summary"] = map[string]any{"rows": s.RowsRead, "players": s.PlayerCount, "rejected": s.RejectedCount, "warnings": s.WarningCount, "cols": s.ColumnCount}
	minO, maxO, minP, maxP, gap := 99, 0, 99, 0, 0
	for _, p := range ds.Players {
		if p.Overall < minO {
			minO = p.Overall
		}
		if p.Overall > maxO {
			maxO = p.Overall
		}
		if p.Potential < minP {
			minP = p.Potential
		}
		if p.Potential > maxP {
			maxP = p.Potential
		}
		if p.Potential > p.Overall {
			gap++
		}
	}
	out["ranges"] = []int{minO, maxO, minP, maxP, gap}
	sizes := []int{1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000}
	reps := 7
	measure := func(x, y []int) pt {
		m, err := benchmark.Measure(x, y, reps)
		if err != nil {
			panic(err)
		}
		return pt{N: len(x), L: m.LCSLength, Sim: 100 * float64(m.LCSLength) / float64(len(x)), ItMs: ms(m.IterativeNs), RecMs: ms(m.RecursiveNs), Cells: m.RecursiveCellsRatio, ItMB: float64(m.IterativeAllocBytes) / 1e6, RecMB: float64(m.RecursiveAllocBytes) / 1e6}
	}
	var dsPts, best, worst []pt
	for _, n := range sizes {
		pop, err := population.Build(ds.Players, population.Config{Mode: "sample", SampleSize: n, Seed: 42}, 0)
		if err != nil {
			panic(err)
		}
		pr, _ := ranking.Build(pop.Players)
		x, y := ranking.IDs(pr.Overall), ranking.IDs(pr.Potential)
		dsPts = append(dsPts, measure(x, y))
		id := make([]int, n)
		rev := make([]int, n)
		for i := range id {
			id[i] = i + 1
			rev[i] = n - i
		}
		best = append(best, measure(id, append([]int(nil), id...)))
		worst = append(worst, measure(id, rev))
		fmt.Fprintln(os.Stderr, n, dsPts[len(dsPts)-1], best[len(best)-1], worst[len(worst)-1])
		runtime.GC()
	}
	out["dataset"], out["best"], out["worst"] = dsPts, best, worst
	// all players
	pop, _ := population.Build(ds.Players, population.Config{Mode: "all_valid"}, 0)
	pr, _ := ranking.Build(pop.Players)
	x, y := ranking.IDs(pr.Overall), ranking.IDs(pr.Potential)
	r := lcs.Iterative(x, y)
	out["all"] = map[string]any{"n": len(x), "lcs": r.Length}
	// N=500 baseline and top10
	pop, _ = population.Build(ds.Players, population.Config{Mode: "sample", SampleSize: 500, Seed: 42}, 0)
	pr, _ = ranking.Build(pop.Players)
	x, y = ranking.IDs(pr.Overall), ranking.IDs(pr.Potential)
	b := lcs.RandomBaseline(x, 30, 42)
	out["n500"] = map[string]any{"lcs": lcs.Iterative(x, y).Length, "base": b}
	pa, _ := ranking.BuildWith(pop.Players, 1)
	out["n500_tie"] = lcs.Iterative(ranking.IDs(pa.Overall), ranking.IDs(pa.Potential)).Length
	out["tied"] = ranking.TiedPlayers(pop.Players, true)
	// small DP example 8 players
	popS, _ := population.Build(ds.Players, population.Config{Mode: "sample", SampleSize: 8, Seed: 7}, 0)
	prS, _ := ranking.Build(popS.Players)
	type pl struct {
		ID   int
		Name string
		O, P int
	}
	var o, p []pl
	for _, q := range prS.Overall {
		o = append(o, pl{q.ID, q.Name, q.Overall, q.Potential})
	}
	for _, q := range prS.Potential {
		p = append(p, pl{q.ID, q.Name, q.Overall, q.Potential})
	}
	rs := lcs.Iterative(ranking.IDs(prS.Overall), ranking.IDs(prS.Potential))
	out["small"] = map[string]any{"overall": o, "potential": p, "lcs": rs}
	out["env"] = benchmark.Env()
	json.NewEncoder(os.Stdout).Encode(out)
}
