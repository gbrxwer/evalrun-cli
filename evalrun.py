'''Run prompt cases against a local stub and score exact matches.'''
from __future__ import annotations

import argparse
import configparser
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence


class CaseError(ValueError):
    '''Raised when a cases file cannot be parsed.'''


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    expected: str
    stub: str


@dataclass(frozen=True)
class RunResult:
    name: str
    prompt: str
    expected: str
    actual: str
    score: float

    @property
    def passed(self) -> bool:
        return self.score == 1.0


def parse_cases(path: Path) -> list[Case]:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with path.open('r', encoding='utf-8') as handle:
            parser.read_file(handle)
    except OSError as exc:
        raise CaseError(f'cannot read {path}: {exc}') from exc
    except configparser.Error as exc:
        raise CaseError(f'invalid INI in {path}: {exc}') from exc

    cases: list[Case] = []
    for section in parser.sections():
        missing = [key for key in ('prompt', 'expected', 'stub') if not parser.has_option(section, key)]
        if missing:
            joined = ', '.join(missing)
            raise CaseError(f'case {section!r} is missing: {joined}')
        cases.append(
            Case(
                name=section,
                prompt=parser.get(section, 'prompt'),
                expected=parser.get(section, 'expected'),
                stub=parser.get(section, 'stub'),
            )
        )
    if not cases:
        raise CaseError(f'no cases found in {path}')
    return cases


def stub_answer(prompt: str, stub: str) -> str:
    '''Return the canned answer for a case, standing in for a model call.'''
    if not prompt.strip():
        return ''
    return stub


def score_exact(expected: str, actual: str) -> float:
    '''Return 1.0 only when both strings match exactly.'''
    return 1.0 if expected == actual else 0.0


Scorer = Callable[[str, str], float]
SCORERS: dict[str, Scorer] = {'exact': score_exact}


def run_cases(cases: Iterable[Case], scorer: Scorer) -> list[RunResult]:
    results: list[RunResult] = []
    for case in cases:
        actual = stub_answer(case.prompt, case.stub)
        score = scorer(case.expected, actual)
        results.append(
            RunResult(
                name=case.name,
                prompt=case.prompt,
                expected=case.expected,
                actual=actual,
                score=score,
            )
        )
    return results


def report_text(results: Sequence[RunResult]) -> str:
    lines: list[str] = []
    for result in results:
        status = 'PASS' if result.passed else 'FAIL'
        lines.append(f'{status} {result.name} score={result.score:.2f}')
        if not result.passed:
            lines.append(f'  expected: {result.expected!r}')
            lines.append(f'  actual:   {result.actual!r}')
    passed = sum(1 for result in results if result.passed)
    lines.append(f'summary: {passed}/{len(results)} passed')
    return '\n'.join(lines)


def report_json(results: Sequence[RunResult]) -> str:
    payload = {
        'results': [
            {
                'name': result.name,
                'score': result.score,
                'passed': result.passed,
                'expected': result.expected,
                'actual': result.actual,
            }
            for result in results
        ],
        'passed': sum(1 for result in results if result.passed),
        'total': len(results),
    }
    return json.dumps(payload, indent=2)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='evalrun',
        description='Run prompt cases against a local stub.',
    )
    parser.add_argument('cases', type=Path, help='INI file with prompt cases')
    parser.add_argument(
        '--scorer',
        choices=sorted(SCORERS),
        default='exact',
        help='scoring function',
    )
    parser.add_argument('--json', action='store_true', help='emit machine-readable results')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cases = parse_cases(args.cases)
    except CaseError as exc:
        print(f'evalrun: {exc}', file=sys.stderr)
        return 2
    results = run_cases(cases, SCORERS[args.scorer])
    print(report_json(results) if args.json else report_text(results))
    return 0 if all(result.passed for result in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
