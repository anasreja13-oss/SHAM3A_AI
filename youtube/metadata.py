"""Builds the request body. Privacy is deliberately a constant, not a setting."""
PRIVACY_STATUS = "public"


def request_body(meta, settings):
    options = settings["youtube"]
    return {
        "snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                    "categoryId": options["category_id"], "defaultLanguage": "ar", "defaultAudioLanguage": "ar"},
        "status": {"privacyStatus": PRIVACY_STATUS, "selfDeclaredMadeForKids": options["made_for_kids"],
                   "containsSyntheticMedia": options["contains_synthetic_media"]},
        "paidProductPlacementDetails": {"hasPaidProductPlacement": False},
    }
