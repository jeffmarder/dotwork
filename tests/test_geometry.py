# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest

from dotwork.geometry import (Circle, Polygon, Rect, bundle, islands, loops, num, rounded_loop,
                              runs)


def area(points):
    """Signed area; positive for a clockwise loop when y grows downward."""
    n = len(points)
    return sum(points[i][0] * points[(i + 1) % n][1] - points[(i + 1) % n][0] * points[i][1]
               for i in range(n)) / 2


class LoopTests(unittest.TestCase):
    def test_one_cell_is_one_clockwise_square(self):
        (loop,) = loops({(2, 3)})
        self.assertEqual(sorted(loop), [(2, 3), (2, 4), (3, 3), (3, 4)])
        self.assertEqual(area(loop), 1)

    def test_a_run_of_cells_has_no_points_along_its_sides(self):
        (loop,) = loops({(0, 0), (1, 0), (2, 0)})
        self.assertEqual(sorted(loop), [(0, 0), (0, 1), (3, 0), (3, 1)])

    def test_an_l_shape_has_six_corners(self):
        (loop,) = loops({(0, 0), (0, 1), (1, 1)})
        self.assertEqual(len(loop), 6)
        self.assertEqual(area(loop), 3)

    def test_cells_touching_at_a_corner_stay_apart(self):
        found = loops({(0, 0), (1, 1)})
        self.assertEqual(len(found), 2)
        self.assertEqual(sorted(area(l) for l in found), [1, 1])

    def test_a_ring_has_an_outer_loop_and_a_hole_the_other_way_round(self):
        ring = {(x, y) for x in range(3) for y in range(3)} - {(1, 1)}
        self.assertEqual(sorted(area(l) for l in loops(ring)), [-1, 9])

    def test_a_checkerboard_gives_one_loop_per_cell(self):
        cells = {(x, y) for x in range(6) for y in range(6) if (x + y) % 2 == 0}
        found = loops(cells)
        self.assertEqual(len(found), len(cells))
        self.assertTrue(all(area(l) == 1 for l in found))

    def test_total_area_matches_the_cell_count(self):
        cells = {(0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (0, 2), (4, 4), (5, 5), (4, 5)}
        self.assertEqual(sum(area(l) for l in loops(cells)), len(cells))


    def test_a_loop_started_where_two_cells_meet_still_closes_on_its_own_cell(self):
        # Every pair of diagonal neighbors, so whichever corner the walk
        # starts from, some loop begins at the shared point.
        for cells in ({(0, 0), (1, 1)}, {(1, 0), (0, 1)}, {(0, 0), (1, 1), (2, 2), (0, 2), (2, 0)}):
            found = loops(cells)
            self.assertEqual(len(found), len(cells))
            self.assertTrue(all(len(l) == 4 for l in found))

    def test_islands_join_by_edges_only(self):
        found = islands({(0, 0), (1, 0), (2, 1), (5, 5), (5, 6)})
        self.assertEqual(found, [{(0, 0), (1, 0)}, {(2, 1)}, {(5, 5), (5, 6)}])


class BundleTests(unittest.TestCase):
    def test_pieces_stay_whole_and_in_order(self):
        pieces = ["M0 0L1 0L1 1Z"] * 10
        paths = bundle(pieces, budget=9)
        self.assertEqual(paths, ["".join(pieces[:3])] * 3 + [pieces[0]])
        self.assertEqual(bundle(pieces), ["".join(pieces)])
        self.assertEqual(bundle([]), [])

    def test_an_arc_costs_more_than_a_line(self):
        self.assertEqual(len(bundle(["M0 0A1 1 0 0 1 1 1Z"] * 4, budget=14)), 2)


class PathTests(unittest.TestCase):
    def test_numbers_are_short(self):
        self.assertEqual([num(1.0), num(0.5), num(2.12345), num(-0.0001)], ["1", "0.5", "2.123", "0"])

    def test_unrounded_loop_is_plain_lines(self):
        (loop,) = loops({(0, 0)})
        path = rounded_loop(loop, 0, 0)
        self.assertNotIn("A", path)
        self.assertEqual(path.count("L"), 3)

    def test_fully_rounded_cell_is_four_clockwise_arcs(self):
        (loop,) = loops({(0, 0)})
        path = rounded_loop(loop, 0.5, 0)
        self.assertEqual(path.count("A0.5 0.5 0 0 1"), 4)

    def test_inward_corners_round_the_other_way(self):
        (loop,) = loops({(0, 0), (0, 1), (1, 1)})
        self.assertEqual(rounded_loop(loop, 0.5, 0).count("A"), 5)
        path = rounded_loop(loop, 0.5, 0.5)
        self.assertEqual(path.count("A0.5 0.5 0 0 1"), 5)
        self.assertEqual(path.count("A0.5 0.5 0 0 0"), 1)

    def test_rect_mirrors_its_corners(self):
        r = Rect(0, 0, 7, 7, (1, 2, 3, 4))
        self.assertEqual(r.mirrored(True, False, 3.5, 3.5).radii, (2, 1, 4, 3))
        self.assertEqual(r.mirrored(False, True, 3.5, 3.5).radii, (4, 3, 2, 1))
        self.assertEqual(Rect(1, 1, 2, 2).mirrored(True, True, 3.5, 3.5), Rect(4, 4, 2, 2))

    def test_rect_radius_is_limited_to_half_a_side(self):
        self.assertIn("A1 1", Rect(0, 0, 2, 4, (9,) * 4).path())

    def test_circle_and_polygon_mirror_and_move(self):
        self.assertEqual(Circle(1, 2, 0.5).mirrored(True, False, 3.5, 3.5), Circle(6, 2, 0.5))
        self.assertEqual(Polygon(((0, 0), (1, 0))).moved(2, 3), Polygon(((2, 3), (3, 3))))

    def test_runs(self):
        cells = {(0, 0), (0, 1), (0, 2), (2, 0), (3, 0)}
        self.assertEqual(sorted(runs(cells, True)), [(0, 0, 3), (2, 0, 1), (3, 0, 1)])
        self.assertEqual(sorted(runs(cells, False)), [(0, 0, 1), (0, 1, 1), (0, 2, 1), (2, 0, 2)])


if __name__ == "__main__":
    unittest.main()
