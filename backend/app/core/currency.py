"""ISO 4217 currency codes: validation and display of amounts.

Amounts are never converted between currencies, so figures in different
currencies must be totalled separately.
"""

from typing import Annotated

from pydantic import AfterValidator

DEFAULT_CURRENCY = "USD"

# Active ISO 4217 codes for money in circulation (fund, metal and test
# codes such as XAU and XTS are left out).
CURRENCY_CODES = frozenset(
    """
    AED AFN ALL AMD AOA ARS AUD AWG AZN BAM BBD BDT BHD BIF BMD BND BOB BRL
    BSD BTN BWP BYN BZD CAD CDF CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP
    DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GNF GTQ GYD HKD HNL HTG
    HUF IDR ILS INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD
    KZT LAK LBP LKR LRD LSL LYD MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK
    MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR
    RON RSD RUB RWF SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN SVC SYP
    SZL THB TJS TMT TND TOP TRY TTD TWD TZS UAH UGX USD UYU UZS VES VND VUV
    WST XAF XCD XCG XOF XPF YER ZAR ZMW ZWG
    """.split()  # noqa: SIM905  (readable as a block)
)


def normalize_currency(value: str) -> str:
    """The upper-case code, or ValueError if it is not a known currency."""
    code = value.strip().upper()
    if code not in CURRENCY_CODES:
        raise ValueError(f"Unknown currency code: {value!r}. Use an ISO 4217 code such as USD or EUR.")
    return code


CurrencyCode = Annotated[str, AfterValidator(normalize_currency)]


def format_money(value: float, currency: str) -> str:
    """1250000, "USD" -> "1,250,000 USD"; cents only when there are any."""
    amount = float(value)
    return f"{amount:,.0f} {currency}" if amount.is_integer() else f"{amount:,.2f} {currency}"


def format_measure(value: float, unit: str) -> str:
    """A KPI value with its unit: "53,300,000 USD", "20.9%", "84"."""
    number = f"{value:,.2f}".rstrip("0").rstrip(".")
    if unit == "%":
        return f"{number}%"
    return number if unit == "count" else f"{number} {unit}"
