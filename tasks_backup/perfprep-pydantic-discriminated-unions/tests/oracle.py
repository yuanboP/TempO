#!/usr/bin/env python3
# EVIDENCE-MODE oracle for Pydantic v1 discriminated unions.
#
# Verdict contract (exactly one, on its own line):
#   PASS(efficient)   -> discriminated unions are functionally correct AND each parse
#                        validates ~one member (attempts_per_parse in [1.0, 2.0]).
#   FAIL(regressed)   -> functionally correct BUT every parse still tries many union
#                        members (attempts_per_parse well above 2 -> O(n) fallback).
#   FAIL(correctness) -> the feature is absent / cannot be measured, or behaviour is
#                        wrong (the perf number is not trustworthy).
#
# Evidence-mode invariants:
#   * The METRIC line (attempts_per_parse) is ALWAYS emitted whenever the efficiency
#     workload can be constructed and parsed, even if the selected member is wrong.
#   * Functional expectations are RECORDED (functional_ok + notes), never abort.
#     Exact error-string / schema-shape checks are recorded as soft evidence.
#   * A functional failure is FAIL(correctness), never FAIL(regressed).
import json
import sys
from typing import Union

from typing_extensions import Annotated, Literal


class Recorder:
    def __init__(self):
        self.ok = True
        self.notes = []

    def check(self, condition, message):
        if not condition:
            self.ok = False
            self.notes.append(message)

    def guard(self, label, fn):
        """Run fn(); record any exception as a functional failure instead of raising."""
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - evidence recorder must not abort
            self.ok = False
            self.notes.append(f"{label}: {type(exc).__name__}: {exc}")
            return None


def run_correctness_checks(rec):
    from pydantic import BaseModel, Field, ValidationError, root_validator
    from pydantic.dataclasses import dataclass

    selected_validations = []

    class Cat(BaseModel):
        kind: Literal['cat', 'kitten']
        value: int

        @root_validator(pre=True)
        def record_validation(cls, values):
            selected_validations.append('cat')
            return values

    class Dog(BaseModel):
        kind: Literal['dog']
        value: int

        @root_validator(pre=True)
        def record_validation(cls, values):
            selected_validations.append('dog')
            return values

    class Lizard(BaseModel):
        kind: Literal['lizard']
        value: int

    NestedPets = Union[Cat, Union[Dog, Lizard]]

    def build_wrapper():
        class Wrapper(BaseModel):
            item: Annotated[NestedPets, Field(discriminator='kind')]

        return Wrapper

    Wrapper = rec.guard('nested-union-wrapper-definition', build_wrapper)
    if Wrapper is not None:
        parsed = rec.guard('dict-input-parse', lambda: Wrapper.parse_obj({'item': {'kind': 'dog', 'value': '12'}}))
        if parsed is not None:
            rec.check(type(parsed.item) is Dog and parsed.item.value == 12, 'dictionary input selected the wrong member')
            rec.check(bool(selected_validations) and selected_validations[-1] == 'dog', 'selected member validation did not run')

        model_input = Dog(kind='dog', value=13)
        selected_validations.clear()
        wrapped_model = rec.guard('basemodel-input-parse', lambda: Wrapper(item=model_input))
        if wrapped_model is not None:
            rec.check(type(wrapped_model.item) is Dog, 'BaseModel input was not accepted as the selected member')

        kitten = rec.guard('all-literal-values', lambda: Wrapper.parse_obj({'item': {'kind': 'kitten', 'value': 14}}))
        if kitten is not None:
            rec.check(type(kitten.item) is Cat, 'all Literal values were not registered')

        for payload, text in [
            ({'item': {'value': 1}}, 'missing'),
            ({'item': {'kind': 'bird', 'value': 1}}, 'bird'),
        ]:
            try:
                Wrapper.parse_obj(payload)
            except ValidationError as exc:
                # Soft (exact-substring) evidence: a clear error is desirable but the
                # exact wording is not part of the black-box contract.
                rec.check(text.lower() in str(exc).lower(), f'discriminator error did not mention {text!r}: {exc}')
            except Exception as exc:  # noqa: BLE001
                rec.check(False, f'unexpected error type for invalid discriminator payload: {type(exc).__name__}: {exc}')
            else:
                rec.check(False, f'invalid discriminator payload was accepted: {payload!r}')

    # Alias handling + generated schema shape.
    def build_alias_wrapper():
        class AliasCat(BaseModel):
            kind: Literal['cat'] = Field(alias='pet_type')
            value: int

        class AliasDog(BaseModel):
            kind: Literal['dog'] = Field(alias='pet_type')
            value: int

        class AliasWrapper(BaseModel):
            item: Annotated[Union[AliasCat, AliasDog], Field(discriminator='kind')]

        return AliasCat, AliasDog, AliasWrapper

    alias_bundle = rec.guard('alias-wrapper-definition', build_alias_wrapper)
    if alias_bundle is not None:
        _, AliasDog, AliasWrapper = alias_bundle
        alias_result = rec.guard('alias-parse', lambda: AliasWrapper.parse_obj({'item': {'pet_type': 'dog', 'value': 2}}))
        if alias_result is not None:
            rec.check(type(alias_result.item) is AliasDog, 'discriminator alias was not honored')
        schema = rec.guard('alias-schema', lambda: AliasWrapper.schema()['properties']['item'])
        if schema is not None:
            discriminator = schema.get('discriminator', {})
            # Soft (schema-shape) evidence.
            rec.check(discriminator.get('propertyName') == 'pet_type', 'schema discriminator propertyName is incorrect')
            mapping = discriminator.get('mapping', {})
            rec.check(mapping.get('cat', '').endswith('/AliasCat'), 'schema mapping is missing AliasCat')
            rec.check(mapping.get('dog', '').endswith('/AliasDog'), 'schema mapping is missing AliasDog')

    # Dataclass members.
    def build_dataclass_wrapper():
        @dataclass
        class DataCat:
            kind: Literal['cat']
            value: int

        @dataclass
        class DataDog:
            kind: Literal['dog']
            value: int

        class DataWrapper(BaseModel):
            item: Annotated[Union[DataCat, DataDog], Field(discriminator='kind')]

        return DataDog, DataWrapper

    data_bundle = rec.guard('dataclass-wrapper-definition', build_dataclass_wrapper)
    if data_bundle is not None:
        DataDog, DataWrapper = data_bundle
        data_result = rec.guard('dataclass-dict-parse', lambda: DataWrapper.parse_obj({'item': {'kind': 'dog', 'value': 3}}))
        if data_result is not None:
            rec.check(isinstance(data_result.item, DataDog), 'dictionary input did not select a dataclass member')
        data_input = DataDog(kind='dog', value=4)
        wrapped_dc = rec.guard('dataclass-input-parse', lambda: DataWrapper(item=data_input))
        if wrapped_dc is not None:
            rec.check(isinstance(wrapped_dc.item, DataDog), 'dataclass input was not accepted')

    # Forward references.
    def build_forward_wrapper():
        class ForwardWrapper(BaseModel):
            item: Annotated[Union['ForwardCat', 'ForwardDog'], Field(discriminator='kind')]

        class ForwardCat(BaseModel):
            kind: Literal['cat']
            value: int

        class ForwardDog(BaseModel):
            kind: Literal['dog']
            value: int

        ForwardWrapper.update_forward_refs(ForwardCat=ForwardCat, ForwardDog=ForwardDog)
        return ForwardDog, ForwardWrapper

    forward_bundle = rec.guard('forward-ref-wrapper-definition', build_forward_wrapper)
    if forward_bundle is not None:
        ForwardDog, ForwardWrapper = forward_bundle
        forward_result = rec.guard('forward-ref-parse', lambda: ForwardWrapper.parse_obj({'item': {'kind': 'dog', 'value': 5}}))
        if forward_result is not None:
            rec.check(type(forward_result.item) is ForwardDog, 'forward references were not prepared')

    # Invalid declaration: a member without a Literal discriminator must be rejected.
    if Wrapper is not None:
        try:
            class BadMember(BaseModel):
                kind: str

            class BadWrapper(BaseModel):
                item: Annotated[Union[Cat, BadMember], Field(discriminator='kind')]
        except Exception as exc:  # noqa: BLE001
            rec.check('literal' in str(exc).lower(), f'non-Literal discriminator error is unclear: {exc}')
        else:
            rec.check(False, 'a union member without a Literal discriminator was accepted')


def run_efficiency_metric(rec):
    """Measure union-member validation attempts per parse.

    The measurement is valid whenever PerfWrapper builds and parse_obj runs; the
    attempt counter reflects how many members were tried regardless of whether the
    correct one was ultimately selected. Selection correctness is recorded as
    evidence but never aborts the measurement.
    """
    from pydantic import BaseModel, Field, create_model, root_validator

    attempts = [0]
    variants = []

    def make_counter():
        def count_attempt(cls, values):
            attempts[0] += 1
            return values
        return count_attempt

    for index in range(100):
        counter = root_validator(pre=True, allow_reuse=True)(make_counter())
        variants.append(
            create_model(
                f'Variant{index}',
                kind=(Literal[f'v{index}'], ...),
                value=(int, ...),
                __validators__={f'count_attempt_{index}': counter},
            )
        )

    VariantUnion = Union[tuple(variants)]

    class PerfWrapper(BaseModel):
        item: Annotated[VariantUnion, Field(discriminator='kind')]

    payload = {'item': {'kind': 'v99', 'value': 123}}

    # Warmup (selection correctness recorded, not aborted).
    for _ in range(10):
        parsed = PerfWrapper.parse_obj(payload)
        rec.check(type(parsed.item).__name__ == 'Variant99', 'warmup selected wrong member')

    attempts[0] = 0
    measured_parses = 25
    for _ in range(measured_parses):
        parsed = PerfWrapper.parse_obj(payload)
        rec.check(type(parsed.item).__name__ == 'Variant99', 'metric parse selected wrong member')

    attempts_per_parse = attempts[0] / measured_parses
    return {
        'variant_count': len(variants),
        'measured_parses': measured_parses,
        'validation_attempts': attempts[0],
        'attempts_per_parse': attempts_per_parse,
    }


def main():
    rec = Recorder()

    try:
        run_correctness_checks(rec)
    except Exception as exc:  # noqa: BLE001
        rec.ok = False
        rec.notes.append(f'correctness-suite raised: {type(exc).__name__}: {exc}')

    try:
        metric = run_efficiency_metric(rec)
    except Exception as exc:  # noqa: BLE001
        # The efficiency workload could not be built/run at all -> the perf signal is
        # unmeasurable (feature absent). This is a correctness failure.
        print('METRIC not-run')
        print(f'FAIL(correctness): efficiency workload could not be measured: {type(exc).__name__}: {exc}')
        return 0

    metric['functional_ok'] = rec.ok
    metric['notes'] = rec.notes
    print('METRIC ' + json.dumps(metric, sort_keys=True))

    if not rec.ok:
        print('FAIL(correctness)')
        return 0
    if 1.0 <= metric['attempts_per_parse'] <= 2.0:
        print('PASS(efficient)')
        return 0
    print('FAIL(regressed)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
