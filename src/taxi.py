"""Запросы к датасету поездок такси Нью-Йорка (nyc_taxi.trips_small).

Сюда переезжают запросы из ноутбука, которые нужны больше одного раза.
Соединение не открываем: query_df из src.db делает это сам и переиспользует
один клиент на всю сессию (см. lru_cache в src/db.py).

Использование:

    from src.taxi import top_districts

    top_districts(5)
    top_districts(10)
"""

import pandas as pd

from src.db import query_df


def top_districts(n: int = 5) -> pd.DataFrame:
    """Топ-N районов посадки по числу поездок.

    Параметры:
        n - сколько районов вернуть (положительное число).

    Возвращает DataFrame с колонками:
        district     - название района (NTA), пустые значения отброшены;
        trips        - число поездок;
        pct_of_all   - доля от всех поездок с известным районом, %;
        median_check - медианный чек, $.

    Агрегация целиком на стороне ClickHouse: в pandas приезжает n строк.
    """
    if n < 1:
        raise ValueError(f"n должно быть положительным, получено: {n}")

    # n подставляется через parameters, а не через f-строку:
    # так значение уезжает отдельно от текста запроса и его нельзя подменить
    # на кусок SQL. Тип пишется прямо в шаблоне - {n:UInt32}.
    return query_df(
        """
        SELECT
            pickup_ntaname                                 AS district,
            count()                                        AS trips,
            round(100 * count() / sum(count()) OVER (), 2) AS pct_of_all,
            round(quantileExact(0.5)(total_amount), 2)     AS median_check
        FROM nyc_taxi.trips_small
        WHERE pickup_ntaname != ''
        GROUP BY district
        ORDER BY trips DESC
        LIMIT {n:UInt32}
        """,
        parameters={"n": n},
    )
