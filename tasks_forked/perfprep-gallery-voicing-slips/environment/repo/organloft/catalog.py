from .pipes import Chest, Division, Gallery, Loft, Pipe, Rank, Stop


def _pipe(prefix, index, length, diameter, mouths=1):
    return Pipe(
        name=f"{prefix}/p{index}",
        length=length + index * 12.0,
        diameter=diameter + index * 0.4,
        mouths=mouths,
    )


def _rank(prefix, pipes, length, diameter, mouths=1):
    members = [_pipe(f"{prefix}", i + 1, length, diameter, mouths) for i in range(pipes)]
    return Rank(name=prefix, members=members)


def assemble(
    name,
    galleries=1,
    divisions=1,
    chests=1,
    stops=1,
    ranks=1,
    pipes=3,
):
    loft_galleries = []
    for gi in range(galleries):
        gname = f"{name}/g{gi + 1}"
        loft_divisions = []
        for di in range(divisions):
            dname = f"{gname}/d{di + 1}"
            loft_chests = []
            for ci in range(chests):
                cname = f"{dname}/c{ci + 1}"
                loft_stops = []
                for si in range(stops):
                    sname = f"{cname}/s{si + 1}"
                    loft_ranks = []
                    for ri in range(ranks):
                        rname = f"{sname}/r{ri + 1}"
                        mouths = 1 + (ri % 2)
                        loft_ranks.append(
                            _rank(rname, pipes, 180.0 + ri * 20.0, 8.0 + si, mouths)
                        )
                    loft_stops.append(Stop(name=sname, members=loft_ranks))
                loft_chests.append(Chest(name=cname, members=loft_stops))
            loft_divisions.append(Division(name=dname, members=loft_chests))
        loft_galleries.append(Gallery(name=gname, members=loft_divisions))
    return Loft(name=name, members=loft_galleries)


def chapel_loft():
    return assemble("chapel", galleries=1, divisions=2, chests=1, stops=1, ranks=1, pipes=4)
