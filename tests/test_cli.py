from tests.support import ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])


class ListWithStatusCommandTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Parable", "Octavia E. Butler", "--status", "done")

    def test_filter_by_a_status_shows_only_that_status(self):
        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "#2 [reading] Kindred by Octavia E. Butler\n")

    def test_filter_by_to_read_and_done(self):
        to_read = self.shelf("list", "--status", "to-read")
        done = self.shelf("list", "--status", "done")

        self.assertEqual(to_read.stdout, "#1 [to-read] Dune by Frank Herbert\n")
        self.assertEqual(done.stdout, "#3 [done] Parable by Octavia E. Butler\n")

    def test_filter_keeps_the_id_order_and_the_format(self):
        self.shelf("add", "Roadside Picnic", "Arkady & Boris Strugatsky")

        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.stdout.splitlines(), [
            "#2 [reading] Kindred by Octavia E. Butler",
        ])

    def test_no_matches_print_a_message_and_exit_zero(self):
        result = self.shelf("list", "--status", "reading")
        self.shelf("finish", "2")
        empty = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("No books", result.stdout)
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertEqual(empty.stdout, "No books with status reading.\n")

    def test_no_matches_on_an_empty_shelf(self):
        self.shelf_path.unlink()

        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")

    def test_an_invalid_status_is_a_usage_error(self):
        result = self.shelf("list", "--status", "finished")

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)

    def test_list_without_a_filter_still_shows_everything(self):
        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
            "#3 [done] Parable by Octavia E. Butler",
        ])


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)
