#!/usr/bin/env python3
"""
Add one sitelink to a campaign.

    python ads/add-sitelink.py 24287062730 "For Parents" "Therapy for teens, by video" \
        "Parents stay in the loop" https://www.newquestcounseling.com/pro/#teens --dry-run

Link text up to 25 characters, each description up to 35. Refuses if the
campaign already has a sitelink with the same text. Same auth as apply-pmax-assets.py.
"""
import argparse
import importlib.util
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("ads_client", Path(__file__).with_name("apply-pmax-assets.py"))
ads_client = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ads_client)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campaign_id")
    ap.add_argument("text")
    ap.add_argument("description1")
    ap.add_argument("description2")
    ap.add_argument("url")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    for value, limit in ((a.text, 25), (a.description1, 35), (a.description2, 35)):
        if len(value) > limit:
            ads_client.die(f"Too long ({len(value)} > {limit}): {value}")
        if "—" in value:
            ads_client.die(f"No em dashes: {value}")

    ads = ads_client.Ads(ads_client.access_token(), os.environ["GOOGLE_ADS_DEVELOPER_TOKEN"])
    ads.detect_version()
    existing = ads.search(
        "SELECT campaign.id, asset.sitelink_asset.link_text FROM campaign_asset "
        f"WHERE campaign.id = {a.campaign_id} AND campaign_asset.field_type = 'SITELINK' "
        "AND campaign_asset.status = 'ENABLED'")
    if any(r["asset"]["sitelinkAsset"]["linkText"].lower() == a.text.lower() for r in existing):
        ads_client.die(f"Campaign already has a sitelink called {a.text!r}.")

    cid = ads_client.CUSTOMER_ID
    tmp = f"customers/{cid}/assets/-1"
    ops = [
        {"assetOperation": {"create": {"resourceName": tmp, "finalUrls": [a.url], "sitelinkAsset": {
            "linkText": a.text, "description1": a.description1, "description2": a.description2}}}},
        {"campaignAssetOperation": {"create": {
            "campaign": f"customers/{cid}/campaigns/{a.campaign_id}", "asset": tmp, "fieldType": "SITELINK"}}},
    ]
    ads._post(f"customers/{cid}/googleAds:mutate", {"mutateOperations": ops, "validateOnly": a.dry_run})
    print(f"{'Validated only, nothing changed' if a.dry_run else 'Added'}: {a.text} -> {a.url}")


if __name__ == "__main__":
    main()
