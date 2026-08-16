# Enum by-name deserialization

Update `marshmallow.fields.Enum` fields configured for by-name deserialization so that they accept only names declared as members of the configured enum type.

Valid member names, including aliases, must continue to deserialize to their enum members. Names of other attributes inherited by or defined on the enum class must raise the field's normal unknown-value `ValidationError`. Keep by-value behavior unchanged.
