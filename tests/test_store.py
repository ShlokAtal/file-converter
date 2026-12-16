from fileconverter.store import LocalStore


def make_file(path, content=b"hello"):
    path.write_bytes(content)
    return path


def test_normal_import_keeps_copy_and_row(tmp_path):
    src = make_file(tmp_path / "doc.txt")
    store = LocalStore(tmp_path / "store")
    imported = store.import_file(src, private=False)
    assert imported.stored is True
    assert imported.path.exists()
    rows = store.list_files()
    assert len(rows) == 1
    assert rows[0][1] == "doc.txt"


def test_same_content_is_stored_once(tmp_path):
    first = make_file(tmp_path / "a.txt")
    second = make_file(tmp_path / "b.txt")
    store = LocalStore(tmp_path / "store")
    store.import_file(first, private=False)
    store.import_file(second, private=False)
    assert len(store.list_files()) == 1
    assert len(list(store.files_dir.iterdir())) == 1


def test_private_import_keeps_nothing(tmp_path):
    src = make_file(tmp_path / "passport.txt")
    store = LocalStore(tmp_path / "store")
    imported = store.import_file(src, private=True)
    assert imported.stored is False
    assert imported.path == src
    assert list(store.files_dir.iterdir()) == []
    assert store.list_files() == []


def test_delete_file_removes_copy_and_row(tmp_path):
    src = make_file(tmp_path / "doc.txt")
    store = LocalStore(tmp_path / "store")
    store.import_file(src, private=False)
    sha, _, _ = store.list_files()[0]
    store.delete_file(sha)
    assert store.list_files() == []
    assert list(store.files_dir.iterdir()) == []


def test_wipe_clears_everything(tmp_path):
    src = make_file(tmp_path / "doc.txt")
    store = LocalStore(tmp_path / "store")
    store.import_file(src, private=False)
    store.wipe()
    assert store.list_files() == []
    assert list(store.files_dir.iterdir()) == []