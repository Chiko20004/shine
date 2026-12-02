import config


def test_env_file_is_ignored_by_git():
    with open(".gitignore", encoding="utf-8") as gitignore_file:
        ignored_lines = gitignore_file.read().splitlines()
    assert ".env" in ignored_lines


def test_env_example_lists_the_keys_without_values():
    with open(".env.example", encoding="utf-8") as example_file:
        lines = example_file.read().splitlines()
    assert "GROQ_API_KEY=" in lines
    assert "ELEVENLABS_API_KEY=" in lines


def test_config_reads_the_keys():
    assert isinstance(config.GROQ_API_KEY, str)
    assert isinstance(config.ELEVENLABS_API_KEY, str)
