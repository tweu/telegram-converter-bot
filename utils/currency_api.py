import time
import aiohttp
from typing import Dict, Tuple

# Кэш курсов валют: timestamp -> {rates}
_rates_cache: Dict[str, float] = {}
_last_fetch_time: float = 0
CACHE_TTL = 3600  # 1 час

# Резервные курсы (на случай отсутствия интернета или ошибки API)
FALLBACK_RATES_FROM_KGS = {
    "KGS": 1.0,
    "USD": 0.0114,   # ~1 USD = 87.5 KGS
    "RUB": 1.05,     # ~1 RUB = 0.95 KGS
    "CNY": 0.082,    # ~1 CNY = 12.2 KGS
    "KZT": 5.45,     # ~1 KGS = 5.45 KZT
}

async def get_exchange_rates() -> Dict[str, float]:
    """
    Получает курсы валют относительно KGS (Базовая валюта: KGS).
    Возвращает словарь: {'USD': 0.0114, 'RUB': 1.05, 'CNY': 0.082, 'KZT': 5.45, 'KGS': 1.0}
    """
    global _rates_cache, _last_fetch_time

    current_time = time.time()
    if _rates_cache and (current_time - _last_fetch_time < CACHE_TTL):
        return _rates_cache

    urls = [
        "https://open.er-api.com/v6/latest/KGS",
        "https://api.exchangerate-api.com/v4/latest/KGS"
    ]

    for url in urls:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    if response.status == 200:
                        data = await response.json()
                        rates = data.get("rates", {})
                        if "USD" in rates and "RUB" in rates:
                            _rates_cache = {
                                "KGS": 1.0,
                                "USD": rates.get("USD", FALLBACK_RATES_FROM_KGS["USD"]),
                                "RUB": rates.get("RUB", FALLBACK_RATES_FROM_KGS["RUB"]),
                                "CNY": rates.get("CNY", FALLBACK_RATES_FROM_KGS["CNY"]),
                                "KZT": rates.get("KZT", FALLBACK_RATES_FROM_KGS["KZT"]),
                            }
                            _last_fetch_time = current_time
                            return _rates_cache
        except Exception:
            continue

    # Если API недоступно, возвращаем резервные курсы
    return FALLBACK_RATES_FROM_KGS

async def convert_currency(amount: float, from_curr: str, to_curr: str) -> Tuple[float, float]:
    """
    Конвертирует сумму из from_curr в to_curr.
    Возвращает (итоговая_сумма, курс_1_единицы).
    """
    rates = await get_exchange_rates()
    from_curr = from_curr.upper()
    to_curr = to_curr.upper()

    if from_curr not in rates or to_curr not in rates:
        raise ValueError(f"Неподдерживаемая валюта: {from_curr} или {to_curr}")

    # Курс относительно KGS
    # 1 KGS = rates[target]
    # Значит 1 from_curr = rates[to_curr] / rates[from_curr]
    rate = rates[to_curr] / rates[from_curr]
    result = amount * rate
    return result, rate

