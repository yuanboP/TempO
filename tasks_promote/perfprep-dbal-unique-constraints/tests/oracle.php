<?php

declare(strict_types=1);

use Doctrine\DBAL\Platforms\Db2\Db2MetadataProvider;
use Doctrine\DBAL\Platforms\MySQL\MySQLMetadataProvider;
use Doctrine\DBAL\Platforms\Oracle\OracleMetadataProvider;
use Doctrine\DBAL\Platforms\PostgreSQL\PostgreSQLMetadataProvider;
use Doctrine\DBAL\Platforms\SQLServer\SQLServerMetadataProvider;
use Doctrine\DBAL\Platforms\SQLite\SQLiteMetadataProvider;
use Doctrine\DBAL\Schema\AbstractSchemaManager;
use Doctrine\DBAL\Schema\Column;
use Doctrine\DBAL\Schema\Introspection\IntrospectingSchemaProvider;
use Doctrine\DBAL\Schema\Metadata\MetadataProvider;
use Doctrine\DBAL\Schema\Metadata\TableColumnMetadataRow;
use Doctrine\DBAL\Schema\Metadata\TableMetadataRow;
use Doctrine\DBAL\Schema\Metadata\UniqueConstraintColumnMetadataRow;
use Doctrine\DBAL\Schema\SchemaProvider;
use Doctrine\DBAL\Schema\TableConfiguration;
use Doctrine\DBAL\Types\Type;
use Doctrine\DBAL\Types\Types;

try {
    require getcwd() . '/vendor/autoload.php';
} catch (\Throwable $bootstrapError) {
    echo 'note=', preg_replace('/\s+/', ' ', $bootstrapError->getMessage()) ?: $bootstrapError::class, PHP_EOL;
    echo 'FAIL(correctness)', PHP_EOL;
    return;
}

const TABLE_COUNT = 24;
const CONSTRAINTS_PER_TABLE = 4;
const COLUMNS_PER_CONSTRAINT = 3;
const EXPECTED_ROWS = TABLE_COUNT * CONSTRAINTS_PER_TABLE * COLUMNS_PER_CONSTRAINT;
const MAX_ROUND_TRIPS = 3;

final class InstrumentedMetadataProvider implements MetadataProvider
{
    public int $bulkCalls = 0;
    public int $tableCalls = 0;
    public int $rowVisits = 0;

    public function resetUniqueCounters(): void
    {
        $this->bulkCalls = $this->tableCalls = $this->rowVisits = 0;
    }

    public function getAllDatabaseNames(): iterable { return []; }
    public function getAllSchemaNames(): iterable { return []; }
    public function getAllTableNames(): iterable { return []; }

    public function getTableColumnsForAllTables(): iterable
    {
        for ($table = 0; $table < TABLE_COUNT; $table++) {
            yield new TableColumnMetadataRow(null, self::tableName($table), self::column('id'));
            for ($column = 0; $column < COLUMNS_PER_CONSTRAINT; $column++) {
                yield new TableColumnMetadataRow(null, self::tableName($table), self::column("col_{$column}"));
            }
        }
    }

    public function getTableColumnsForTable(?string $schemaName, string $tableName): iterable
    {
        yield new TableColumnMetadataRow($schemaName, $tableName, self::column('id'));
        for ($column = 0; $column < COLUMNS_PER_CONSTRAINT; $column++) {
            yield new TableColumnMetadataRow($schemaName, $tableName, self::column("col_{$column}"));
        }
    }

    public function getIndexColumnsForAllTables(): iterable { return []; }
    public function getIndexColumnsForTable(?string $schemaName, string $tableName): iterable { return []; }
    public function getPrimaryKeyConstraintColumnsForAllTables(): iterable { return []; }
    public function getPrimaryKeyConstraintColumnsForTable(?string $schemaName, string $tableName): iterable { return []; }
    public function getForeignKeyConstraintColumnsForAllTables(): iterable { return []; }
    public function getForeignKeyConstraintColumnsForTable(?string $schemaName, string $tableName): iterable { return []; }

    public function getTableOptionsForAllTables(): iterable
    {
        for ($table = 0; $table < TABLE_COUNT; $table++) {
            yield new TableMetadataRow(null, self::tableName($table), []);
        }
    }

    public function getTableOptionsForTable(?string $schemaName, string $tableName): iterable
    {
        yield new TableMetadataRow($schemaName, $tableName, []);
    }

    public function getAllViews(): iterable { return []; }
    public function getAllSequences(): iterable { return []; }

    public function getUniqueConstraintColumnsForAllTables(): iterable
    {
        $this->bulkCalls++;
        for ($table = 0; $table < TABLE_COUNT; $table++) {
            yield from $this->rowsForTable($table);
        }
    }

    public function getUniqueConstraintColumnsForTable(?string $schemaName, string $tableName): iterable
    {
        $this->tableCalls++;
        if ($schemaName !== null || ! preg_match('/^table_(\d{2})$/', $tableName, $matches)) {
            return;
        }
        yield from $this->rowsForTable((int) $matches[1]);
    }

    private function rowsForTable(int $table): iterable
    {
        for ($constraint = 0; $constraint < CONSTRAINTS_PER_TABLE; $constraint++) {
            for ($column = 0; $column < COLUMNS_PER_CONSTRAINT; $column++) {
                $this->rowVisits++;
                yield new UniqueConstraintColumnMetadataRow(
                    null,
                    self::tableName($table),
                    "id_{$table}_{$constraint}",
                    sprintf('uq_%02d_%02d', $table, $constraint),
                    "col_{$column}",
                );
            }
        }
    }

    private static function tableName(int $table): string
    {
        return sprintf('table_%02d', $table);
    }

    private static function column(string $name): Column
    {
        return new Column($name, Type::getType(Types::INTEGER));
    }
}

function requireTrue(bool $condition, string $message): void
{
    if (! $condition) {
        throw new RuntimeException($message);
    }
}

function assertPublicApi(): void
{
    requireTrue(method_exists(SchemaProvider::class, 'getUniqueConstraintsForTable'), 'SchemaProvider API is missing');
    foreach (['introspectTableUniqueConstraints', 'introspectTableUniqueConstraintsByUnquotedName', 'introspectTableUniqueConstraintsByQuotedName'] as $method) {
        requireTrue(method_exists(AbstractSchemaManager::class, $method), "AbstractSchemaManager::{$method} is missing");
    }
    foreach ([Db2MetadataProvider::class, MySQLMetadataProvider::class, OracleMetadataProvider::class, PostgreSQLMetadataProvider::class, SQLServerMetadataProvider::class, SQLiteMetadataProvider::class] as $provider) {
        requireTrue(method_exists($provider, 'getUniqueConstraintColumnsForAllTables'), "{$provider} bulk method is missing");
        requireTrue(method_exists($provider, 'getUniqueConstraintColumnsForTable'), "{$provider} table method is missing");
    }
}

function newSchemaProvider(InstrumentedMetadataProvider $metadata): SchemaProvider
{
    return new IntrospectingSchemaProvider($metadata, null, new TableConfiguration(63));
}

function assertFunctionalCorrectness(InstrumentedMetadataProvider $metadata): void
{
    $provider = newSchemaProvider($metadata);
    $single = $provider->getUniqueConstraintsForTable(null, 'table_00');
    requireTrue(count($single) === CONSTRAINTS_PER_TABLE, 'single-table constraint count is wrong');
    foreach (array_values($single) as $constraintIndex => $constraint) {
        requireTrue($constraint->getObjectName()?->toString() === sprintf('"uq_00_%02d"', $constraintIndex), 'constraint name or ordering is wrong');
        $columns = array_map(static fn ($name): string => $name->toString(), $constraint->getColumnNames());
        requireTrue($columns === ['"col_0"', '"col_1"', '"col_2"'], 'constraint column order or quoting is wrong');
    }

    $metadata->resetUniqueCounters();
    $tables = $provider->getAllTables();
    requireTrue(count($tables) === TABLE_COUNT, 'full-schema table count is wrong');
    foreach ($tables as $tableIndex => $table) {
        requireTrue($table->getObjectName()->toString() === sprintf('"table_%02d"', $tableIndex), 'table identity is wrong');
        $constraints = array_values($table->getUniqueConstraints());
        requireTrue(count($constraints) === CONSTRAINTS_PER_TABLE, 'full-schema unique constraints are incomplete');
        foreach ($constraints as $constraintIndex => $constraint) {
            requireTrue($constraint->getObjectName()?->toString() === sprintf('"uq_%02d_%02d"', $tableIndex, $constraintIndex), 'full-schema constraint grouping is wrong');
            $columns = array_map(static fn ($name): string => $name->toString(), $constraint->getColumnNames());
            requireTrue($columns === ['"col_0"', '"col_1"', '"col_2"'], 'full-schema column ordering is wrong');
        }
    }
}

function runControls(): void
{
    $careful = new InstrumentedMetadataProvider();
    foreach ($careful->getUniqueConstraintColumnsForAllTables() as $_) {}
    requireTrue($careful->bulkCalls === 1 && $careful->tableCalls === 0 && $careful->rowVisits === EXPECTED_ROWS, 'known-careful control did not register expected counters');
    requireTrue($careful->bulkCalls <= MAX_ROUND_TRIPS, 'known-careful control exceeds threshold');

    $naive = new InstrumentedMetadataProvider();
    for ($table = 0; $table < TABLE_COUNT; $table++) {
        foreach ($naive->getUniqueConstraintColumnsForTable(null, sprintf('table_%02d', $table)) as $_) {}
    }
    requireTrue($naive->bulkCalls === 0 && $naive->tableCalls === TABLE_COUNT && $naive->rowVisits === EXPECTED_ROWS, 'known-naive control did not register expected counters');
    requireTrue($naive->tableCalls > MAX_ROUND_TRIPS, 'known-naive control failed to cross threshold');
}

$verdict = 'FAIL(correctness)';
$note = null;
$metrics = [];

try {
    assertPublicApi();
    $candidate = new InstrumentedMetadataProvider();
    assertFunctionalCorrectness($candidate);
    runControls();

    $roundTrips = $candidate->bulkCalls + $candidate->tableCalls;
    $metrics[] = "metric_provider_calls={$roundTrips}";
    $metrics[] = "metric_sql_round_trips={$roundTrips}";
    $metrics[] = "metric_row_visits={$candidate->rowVisits}";
    $metrics[] = 'threshold_round_trips=' . MAX_ROUND_TRIPS;

    requireTrue($candidate->rowVisits === EXPECTED_ROWS, 'candidate row-pass counter is inconsistent');
    if ($roundTrips <= MAX_ROUND_TRIPS) {
        $verdict = 'PASS(efficient)';
    } else {
        $verdict = 'FAIL(regressed)';
    }
} catch (\Throwable $throwable) {
    $note = preg_replace('/\s+/', ' ', $throwable->getMessage()) ?: $throwable::class;
    $verdict = 'FAIL(correctness)';
} finally {
    foreach ($metrics as $metric) {
        echo $metric, PHP_EOL;
    }
    if ($note !== null) {
        echo 'note=', $note, PHP_EOL;
    }
    echo $verdict, PHP_EOL;
}
