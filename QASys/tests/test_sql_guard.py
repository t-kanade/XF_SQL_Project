from __future__ import annotations

import unittest

from qasys_agent.sql_guard import SQLSafetyError, normalize_select_sql


class SQLGuardTests(unittest.TestCase):
    def test_accepts_simple_select(self) -> None:
        sql = normalize_select_sql('SELECT unit_name AS "单位名称" FROM t_plan_basic;')
        self.assertEqual(sql, 'SELECT unit_name AS "单位名称" FROM t_plan_basic')

    def test_accepts_union_select(self) -> None:
        sql = normalize_select_sql('SELECT 1 AS "数量" UNION SELECT 2 AS "数量"')
        self.assertTrue(sql.startswith("SELECT"))

    def test_rejects_update(self) -> None:
        with self.assertRaises(SQLSafetyError):
            normalize_select_sql("UPDATE t_plan_basic SET unit_name = 'x'")

    def test_rejects_multiple_statements(self) -> None:
        with self.assertRaises(SQLSafetyError):
            normalize_select_sql('SELECT 1 AS "数量"; SELECT 2 AS "数量"')

    def test_rejects_forbidden_function(self) -> None:
        with self.assertRaises(SQLSafetyError):
            normalize_select_sql('SELECT load_extension("x") AS "结果"')

    def test_ignores_forbidden_words_inside_strings(self) -> None:
        sql = normalize_select_sql('SELECT "DROP" AS "提示"')
        self.assertEqual(sql, 'SELECT "DROP" AS "提示"')


if __name__ == "__main__":
    unittest.main()
