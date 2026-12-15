from datetime import date, datetime, timedelta


PREGNANCY_DURATION_DAYS = 280


# =====================================================
# DATE UTILITIES
# =====================================================

def parse_date(value):

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    return date.fromisoformat(str(value))


def estimate_due_date(lmp_date):

    lmp = parse_date(lmp_date)

    if not lmp:
        return None

    if lmp > date.today():
        raise ValueError(
            "Last period date cannot be in the future."
        )

    return lmp + timedelta(
        days=PREGNANCY_DURATION_DAYS
    )


# =====================================================
# PREGNANCY DURATION
# =====================================================

def calculate_gestational_age(
    estimated_due_date,
    reference_date=None,
):

    due_date = parse_date(
        estimated_due_date
    )

    reference = (
        parse_date(reference_date)
        or date.today()
    )

    if not due_date:
        return None

    total_days = (
        PREGNANCY_DURATION_DAYS
        - (due_date - reference).days
    )

    if total_days < 0:
        return None

    weeks, days = divmod(
        total_days,
        7,
    )

    return {
        "weeks": weeks,
        "days": days,
        "total_days": total_days,
        "as_of": reference.isoformat(),
        "display": f"{weeks} weeks {days} days",
    }


# =====================================================
# PREGNANCY DATING
# =====================================================

def resolve_dating(
    lmp_date=None,
    estimated_due_date=None,
    dating_method="unknown",
):

    lmp = parse_date(lmp_date)

    due_date = parse_date(
        estimated_due_date
    )

    if lmp and lmp > date.today():

        raise ValueError(
            "Last period date cannot be in the future."
        )

    if dating_method == "lmp":

        if not lmp:

            raise ValueError(
                "Last period date is required."
            )

        calculated_due = estimate_due_date(lmp)

        if (
            due_date is not None
            and due_date != calculated_due
        ):

            raise ValueError(
                "Estimated delivery date does not "
                "match LMP-based dating."
            )

        return {
            "estimated_due_date": calculated_due,
            "dating_method": "lmp",
        }

    if dating_method in (
        "ultrasound",
        "art",
        "clinician",
    ):

        if not due_date:

            raise ValueError(
                "Enter the documented delivery date."
            )

        if lmp and due_date <= lmp:

            raise ValueError(
                "Delivery date must follow "
                "the last period date."
            )

        return {
            "estimated_due_date": due_date,
            "dating_method": dating_method,
        }

    # Automatically calculate when only LMP is known.

    if lmp and not due_date:

        return {
            "estimated_due_date": estimate_due_date(lmp),
            "dating_method": "lmp",
        }

    # Preserve an undocumented due date without
    # treating its source as clinically established.

    if due_date:

        if lmp and due_date <= lmp:

            raise ValueError(
                "Delivery date must follow "
                "the last period date."
            )

        return {
            "estimated_due_date": due_date,
            "dating_method": "unknown",
        }

    return {
        "estimated_due_date": None,
        "dating_method": "unknown",
    }


# =====================================================
# EXISTING RECORD VALIDATION
# =====================================================

def dating_requires_review(record):

    try:

        lmp = parse_date(
            record.get("lmp_date")
        )

        due = parse_date(
            record.get("estimated_due_date")
        )

    except (ValueError, TypeError):

        return True

    method = record.get(
        "dating_method",
        "unknown",
    )

    confirmed = bool(
        record.get("dating_confirmed")
    )

    if lmp and lmp > date.today():
        return True

    if lmp and due and due <= lmp:
        return True

    if method == "lmp":

        if not lmp or not due:
            return True

        if due != estimate_due_date(lmp):
            return True

    if (
        due
        and method == "unknown"
    ):

        return True

    if (
        method in (
            "ultrasound",
            "art",
            "clinician",
        )
        and not due
    ):

        return True

    if confirmed and (
        not due
        or method == "unknown"
    ):

        return True

    return False


# =====================================================
# PREGNANCY RESPONSE
# =====================================================

def enrich_pregnancy(record):

    result = dict(record)

    fetuses = result.get(
        "fetuses",
        [],
    )

    count = len(fetuses)

    pregnancy_types = {
        0: "Not Confirmed",
        1: "Singleton",
        2: "Twins",
        3: "Triplets",
    }

    result["fetus_count"] = (
        count if count else None
    )

    result["pregnancy_type"] = (
        pregnancy_types.get(
            count,
            "Multiple Pregnancy",
        )
    )

    confirmed = bool(
        result.get("dating_confirmed")
    )

    needs_review = dating_requires_review(
        result
    )

    result["dating_confirmed"] = confirmed

    result["dating_requires_review"] = needs_review

    result["dating_status"] = (

        "Requires Review"

        if needs_review

        else "Confirmed"

        if confirmed

        else "Provisional"

        if result.get("estimated_due_date")

        else "Not Available"

    )

    result["gestational_age"] = None

    if (
        result.get("status") == "active"
        and not needs_review
    ):

        result["gestational_age"] = (
            calculate_gestational_age(
                result.get(
                    "estimated_due_date"
                )
            )
        )

    return result
