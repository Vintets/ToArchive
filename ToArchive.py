#!/usr/bin/env python

"""
Added date to name file and added file to archive.

/*******************************************************
 * Copyright 2026 Vintets <programmer@vintets.ru> - All Rights Reserved
 * Written by Vintets <programmer@vintets.ru>, July 2026
*******************************************************/

# for python 3.12.0 and over
"""


from functools import lru_cache
# import json
import os
from pathlib import Path
import re
import sys
from time import sleep
import tomllib
from typing import Any

from __about__ import __author__, __copyright__, __title__, __version__
from accessory import (add_date_to_filename, authorship, check_version, cprint,
                       create_dirs, exit_from_program, init_console, logger)
import errors as err
import py7zr
import win32com.client


CONFIG_FILE = 'config.toml'
CONFIG_MAIN_SECTION = 'main'
DEFAULT_CONFIG = {'main': {'path_to_archive': '', 'archive_name': ''}}


def get_transferred_argument() -> str:
    try:
        arg = sys.argv[1]
    except IndexError:
        raise err.ArgumentNotPassedError()  # from None
    return arg


def validate_transferred_argument(arg: str) -> Path:
    file_in = Path(arg)
    if not file_in.exists():
        # if lnk file
        file_in_lnk = Path(f'{arg}.lnk')
        if not file_in_lnk.exists():
            raise err.FileNotExistError(str(file_in))
        else:
            file_in = file_in_lnk
    elif not file_in.is_file():
        raise err.ArgumentIsNotFileError(str(file_in))
    return file_in


def validate_target_file_in_link(file_in_lnk: Path) -> None:
    if not file_in_lnk.exists():
        raise err.FileNotExistError(str(file_in_lnk), ext_info='По ссылке (ярлыку) ')
    elif not file_in_lnk.is_file():
        raise err.ArgumentIsNotFileError(str(file_in_lnk))


def is_link(file_in: Path) -> Path:
    if file_in.suffix == '.lnk':
        shell = win32com.client.Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(str(file_in))
        target_file = Path(shortcut.TargetPath)
        validate_target_file_in_link(target_file)
        print(f'Ярлык содержит путь:\n{target_file}')
    else:
        target_file = file_in
    return target_file


@lru_cache
def read_config(target_path: Path) -> dict[str, Any]:
    try:
        with open(target_path.joinpath(CONFIG_FILE), 'rb') as f:
            config = tomllib.load(f)
            _ = config[CONFIG_MAIN_SECTION]
    except FileNotFoundError:
        print('Файл конфига не найден')
        config = DEFAULT_CONFIG
    except KeyError:
        raise err.NotSECTIONError(CONFIG_MAIN_SECTION, tuple(config.keys()))
    return config


def parse_config(config: dict[str, Any], section: str, target_path: Path) -> dict[str, Any]:
    config = config.get(section, config[CONFIG_MAIN_SECTION])
    processed_path_to_archive = get_path_to_archive(config)
    # print(f'{processed_path_to_archive=}')
    config['output_folder'] = target_path.joinpath(processed_path_to_archive)
    print_config(config)
    return config


def get_path_to_archive(config: dict[str, Any]) -> str:
    path_to_archive = config.get('path_to_archive', '')
    if '%' in path_to_archive:
        tpl = re.compile(r'(%.+?%)')
        result = re.sub(tpl, environment_variable, path_to_archive)
    else:
        result = path_to_archive
    return result


def environment_variable(math: re.Match[str]) -> str:
    print(f'{math=}')
    return os.environ.get(math.group(0)[1:-1], math.group(0))


def print_config(config: dict[str, Any]) -> None:
    # config_str = {key: str(value) for key, value in config.items()}
    # print(json.dumps(config_str, indent=4, ensure_ascii=False))
    # print(f'{config=}')
    print(f'{CONFIG_FILE}')
    for key, value in config.items():
        print(f"    '{key}': '{str(value)}'")


def add_to_archive(config: dict[str, Any], cur_name: Path, new_name: Path) -> Path:
    output_folder: Path = config['output_folder']
    create_dirs(output_folder)
    archive_name = str(config.get('archive_name', ''))
    arch_name = archive_name if archive_name != '' else cur_name.stem
    archive = output_folder.joinpath(f'{arch_name}.7z')
    try:
        with py7zr.SevenZipFile(archive, 'a') as arch:
            arch.write(cur_name, arcname=new_name.name)
    except PermissionError:
        raise err.FileIsLockedError(str(archive))
    return archive


def main() -> None:
    arg = get_transferred_argument()
    file_in = validate_transferred_argument(arg)
    cur_name = is_link(file_in)
    target_path = file_in.parent
    config = parse_config(read_config(target_path), section=cur_name.stem, target_path=target_path)
    if config.get('not_add_date', False):
        new_name = cur_name
        cprint(f'20Архивируем файл ^14_{str(cur_name)} ^20_со старым именем ')
    else:
        new_name = add_date_to_filename(cur_name)
        cprint(f'20Архивируем файл ^14_{str(cur_name)} ^20_с новым именем ^13_{str(new_name.name)}')
    archive = add_to_archive(config, cur_name=cur_name, new_name=new_name)
    logger.info(f'Файл {str(cur_name.name)} добавлен в архив {str(archive)}')


if __name__ == '__main__':
    init_console(width=120, hight=50)
    check_version(version=(3, 12, 0))
    # PATH_SCRIPT = Path(__file__).parent
    # print(f'PATH_SCRIPT {PATH_SCRIPT}')
    # os.chdir(PATH_SCRIPT)
    # print(Path.cwd())

    authorship(__author__, __title__, __version__, __copyright__)  # width=_width

    try:
        main()
        sleep(5)
    except KeyboardInterrupt:
        logger.info('Отмена. Скрипт остановлен.')
        exit_from_program(code=0)
    except (err.ArgumentNotPassedError,
            err.FileNotExistError,
            err.ArgumentIsNotFileError,
            err.FileIsLockedError,
            ) as e:
        logger.error(e)
        err.process_critical_exception()
    except Exception as e:
        logger.critical(e)  # __str__()
        raise e
        err.process_critical_exception()
    # input()
    exit_from_program(code=0, close=True)
