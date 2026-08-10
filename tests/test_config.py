import textwrap

from relay.config import channels_in_use, load_pairs

PAIRS_YAML = textwrap.dedent(
    """
    pairs:
      - name: "alex-marie"
        translate: true
        endpoints:
          a:
            channel: telegram
            recipient: "555"
            language: en
            style: casual
          b:
            channel: discord
            recipient: "999"
            identity: "999"
            language: fr
            style: friendly
    """
)


def test_load_pairs(tmp_path):
    p = tmp_path / "pairs.yaml"
    p.write_text(PAIRS_YAML)

    pairs = load_pairs(str(p))

    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.name == "alex-marie"
    assert pair.translate is True
    assert pair.a.channel == "telegram"
    assert pair.a.identity is None
    assert pair.b.channel == "discord"
    assert pair.b.identity == "999"
    assert pair.b.language == "fr"


def test_channels_in_use(tmp_path):
    p = tmp_path / "pairs.yaml"
    p.write_text(PAIRS_YAML)

    pairs = load_pairs(str(p))

    assert channels_in_use(pairs) == {"telegram", "discord"}


def test_load_pairs_empty_raises(tmp_path):
    p = tmp_path / "pairs.yaml"
    p.write_text("pairs: []\n")

    try:
        load_pairs(str(p))
        assert False, "expected ValueError"
    except ValueError:
        pass
