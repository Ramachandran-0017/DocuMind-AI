from app.services.classifier import classify


def test_classifier():
    label, score, report = classify(
        "Invoice number INV-902 vendor name due date subtotal tax total"
    )
    assert label == "Invoice" and score > 0
    assert classify("zzzzyxy")[0] == "Other"
    assert len(report["validation"]) == 9
    assert sum(map(sum, report["confusion"])) == report["splits"][2]
