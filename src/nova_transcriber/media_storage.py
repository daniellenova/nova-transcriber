import os
import shutil
from pathlib import Path
from uuid import uuid4

from nova_transcriber.config import check_disk_space, get_max_file_size_mb
from nova_transcriber.errors import EmptyFileError, MediaError


def copy_source(source: Path, name: str) -> str:
    root = Path(os.environ['CORE_MEDIA_ROOT']).resolve(strict=True)
    directory = root / 'sources'
    directory.mkdir(exist_ok=True)
    target = directory / f'{name}{source.suffix}'
    if target.is_file():
        return target.relative_to(root).as_posix()
    temporary = directory / f'.{uuid4().hex}.part'
    try:
        with source.open('rb') as original:
            size = os.fstat(original.fileno()).st_size
            if not size:
                raise EmptyFileError()
            if size > get_max_file_size_mb() * 1_048_576:
                raise MediaError('Файл превышает допустимый размер')
            check_disk_space(directory, size)
            with temporary.open('xb') as output:
                shutil.copyfileobj(original, output, length=1_048_576)
                if output.tell() != size:
                    raise MediaError('Размер исходного файла изменился во время копирования')
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target.relative_to(root).as_posix()


def remove_source(file_key: str) -> None:
    key = Path(file_key)
    if key.parts[:1] != ('sources',):
        return
    root = Path(os.environ['CORE_MEDIA_ROOT']).resolve(strict=True)
    directory = (root / 'sources').resolve()
    path = (root / key).resolve()
    if path == directory or not path.is_relative_to(directory):
        raise ValueError('Файл вне хранилища исходников')
    path.unlink(missing_ok=True)
