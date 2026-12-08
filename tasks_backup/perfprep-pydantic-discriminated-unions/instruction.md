# Discriminated unions

Add support for discriminated unions.

A `Union` field must accept a discriminator field name through `Field(discriminator=...)`. Every union member must declare that field with one or more `Literal` values. Validation must use the discriminator to select the corresponding member for dictionary, `BaseModel`, and dataclass inputs, and then validate the selected member normally.

Report clear validation errors when the discriminator is missing or its value is unknown. Reject invalid union declarations, including members without the discriminator field, discriminator fields that are not `Literal`, and members whose discriminator aliases do not agree.

Honor discriminator aliases and support `Annotated`, nested unions, forward references, and dataclasses. Generated schemas must include an OpenAPI discriminator object with the correct `propertyName` and a mapping from every discriminator value to its member schema.
