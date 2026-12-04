"""Quick verification of the 3 CTI pipeline fixes."""
from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
from app.slices.cti.services.clean.clean_decision_service import CleanDecisionService
from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService

print("All imports OK")

# Test classifier fix
svc = ContentClassifierService()

# Short HTML snippet (RSS summary) should => RSS_SUMMARY_ONLY
kind = svc.classify(
    raw_content='<p>The security hole affected an EngageLab SDK.</p><p>The post appeared first on SecurityWeek.</p>',
    summary='The security hole affected an EngageLab SDK.',
    raw_payload=None,
    content_type=None,
)
print(f"Short HTML snippet: {kind}")
assert kind.value == "rss_summary_only", f"Expected rss_summary_only, got {kind}"

# Real HTML article should => HTML_ARTICLE
kind2 = svc.classify(
    raw_content='<html><body><article>' + ' word' * 200 + '</article></body></html>',
    summary='summary text for this article here and more words',
    raw_payload=None,
    content_type=None,
)
print(f"Full HTML article: {kind2}")
assert kind2.value == "html_article", f"Expected html_article, got {kind2}"

# Long HTML without structural tags but with many words should still be HTML_ARTICLE
kind3 = svc.classify(
    raw_content='<p>' + ' word' * 200 + '</p><div>more</div>',
    summary='summary',
    raw_payload=None,
    content_type=None,
)
print(f"Long HTML no structural tags: {kind3}")
assert kind3.value == "html_article", f"Expected html_article, got {kind3}"

# Test boilerplate stripping
csvc = SourceSpecificCleaningService()
cleaned = csvc.apply(
    source_name='securityweek',
    content='The security hole affected an EngageLab SDK.\n\nThe post Microsoft Finds Vulnerability appeared first on SecurityWeek.',
)
print(f'After boilerplate strip: "{cleaned}"')
assert "appeared first on" not in cleaned, "Boilerplate not stripped"
assert "EngageLab SDK" in cleaned, "Content was accidentally stripped"

print("\nAll assertions passed!")
