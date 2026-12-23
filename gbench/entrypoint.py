# -*- coding: utf-8 -*-
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Lightweight command dispatcher for gbench."""

import sys


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)

    if "--doctor" in args:
        from .doctor import main as doctor_main

        args.remove("--doctor")
        return doctor_main(args)

    from .cli import main as cli_main

    if argv is None:
        return cli_main()

    return cli_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
