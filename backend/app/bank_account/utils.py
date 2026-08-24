import secrets
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status

from backend.app.bank_account.enums import AccountCurrencyEnum
from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


def get_currency_code(currency: AccountCurrencyEnum) -> str:
    currency_codes = {
        AccountCurrencyEnum.USD: settings.CURRENCY_CODE_USD,
        AccountCurrencyEnum.EUR: settings.CURRENCY_CODE_EUR,
        AccountCurrencyEnum.GBP: settings.CURRENCY_CODE_GBP,
        AccountCurrencyEnum.KES: settings.CURRENCY_CODE_KES,
    }
    currency_code = currency_codes.get(currency)

    if not currency_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"status": "error", "message": f"Invalid currency: {currency}"},
        )
    return currency_code

def split_into_digits(number: str | int) -> list[int]:
    return [int(digit) for digit in str(number)]


def calculate_luhn_check_digit(number: str) -> int:
    """
    Luhn algorithm — a check digit for catching transcription errors
    (typos), not a security measure. See NOTES.md Stage 6.1-6.2 for the
    step-by-step walkthrough.
    """
    digits = split_into_digits(number)

    # Odd positions counting from the right, taken as-is.
    odd_digits = digits[-1::-2]
    # Even positions counting from the right, doubled — if the doubled
    # value is two digits, its digits are summed (equivalent to
    # subtracting 9).
    even_digits = digits[-2::-2]

    total = sum(odd_digits)
    for digit in even_digits:
        doubled = digit * 2
        total += sum(split_into_digits(doubled))

    # The outer % 10 handles the edge case where total is already a
    # multiple of 10 — without it, 10 - 0 would yield 10, not a single digit.
    return (10 - (total % 10)) % 10

def generate_account_number(currency: AccountCurrencyEnum) -> str:
    try:
        if not all([settings.BANK_CODE, settings.BANK_BRANCH_CODE]):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"status": "error", "message": "Bank or Branch code not configured"},
            )

        currency_code = get_currency_code(currency)
        prefix = f"{settings.BANK_CODE}{settings.BANK_BRANCH_CODE}{currency_code}"
        remaining_digits = 16 - len(prefix) - 1

        # secrets.choice, not random.choice — random's Mersenne Twister is
        # predictable once enough output is observed. secrets uses the
        # OS's cryptographically secure source, so account numbers can't
        # be guessed in advance. See NOTES.md Stage 6.2.
        random_digits = "".join(secrets.choice("0123456789") for _ in range(remaining_digits))

        partial_account_number = f"{prefix}{random_digits}"
        check_digit = calculate_luhn_check_digit(partial_account_number)

        return f"{partial_account_number}{check_digit}"

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating account number: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to generate account number"},
        )

EXCHANGE_RATES = {
    "USD": {"EUR": Decimal("0.93"), "GBP": Decimal("0.79"), "KES": Decimal("163.50")},
    "EUR": {"USD": Decimal("1.08"), "GBP": Decimal("0.75"), "KES": Decimal("176.23")},
    "GBP": {"USD": Decimal("1.26"), "EUR": Decimal("1.17"), "KES": Decimal("205.70")},
    "KES": {"USD": Decimal("0.0061"), "GBP": Decimal("0.0049"), "EUR": Decimal("0.0057")},
}

CONVERSION_FEE_RATE = Decimal("0.005")


def get_exchange_rate(from_currency: AccountCurrencyEnum, to_currency: AccountCurrencyEnum) -> Decimal:
    if from_currency == to_currency:
        return Decimal("1.0")

    try:
        rate = EXCHANGE_RATES[from_currency.value][to_currency.value]
        return rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": f"Exchange rate not available for {from_currency.value} to {to_currency.value}",
            },
        )

def calculate_conversion(
    amount: Decimal,
    from_currency: AccountCurrencyEnum,
    to_currency: AccountCurrencyEnum,
) -> tuple[Decimal, Decimal, Decimal]:
    """Returns (converted_amount, exchange_rate, conversion_fee).

    Fee is deducted BEFORE the exchange rate is applied — the fee is
    charged in the source currency, so the user can see exactly how much
    of their original amount they lose to fees, independent of the rate.
    See NOTES.md Stage 6.2.
    """
    if from_currency == to_currency:
        return amount, Decimal("1.0"), Decimal("0")

    exchange_rate = get_exchange_rate(from_currency, to_currency)

    conversion_fee = (amount * CONVERSION_FEE_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    amount_after_fee = amount - conversion_fee
    converted_amount = (amount_after_fee * exchange_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return converted_amount, exchange_rate, conversion_fee
