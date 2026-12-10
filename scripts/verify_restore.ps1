param(
    [string]$SourceDatabase = 'millos'
)

$ErrorActionPreference = 'Stop'
if ($SourceDatabase -ne 'millos') {
    throw 'This development drill only accepts the local millos database.'
}

$container = (docker compose ps -q postgres).Trim()
if (-not $container) { throw 'Local PostgreSQL container is not running.' }
$suffix = [guid]::NewGuid().ToString('N').Substring(0, 12)
$restoreDatabase = "millos_restore_$suffix"
$archive = "/tmp/millos_restore_$suffix.dump"
$adminPassword = 'millos_admin_dev_only_change_me'
$created = $false

try {
    & docker exec -e "PGPASSWORD=$adminPassword" $container pg_dump -U millos_admin -d $SourceDatabase -Fc -f $archive
    if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed.' }
    & docker exec -e "PGPASSWORD=$adminPassword" $container createdb -U millos_admin $restoreDatabase
    if ($LASTEXITCODE -ne 0) { throw 'Creating isolated restore database failed.' }
    $created = $true
    & docker exec -e "PGPASSWORD=$adminPassword" $container pg_restore -U millos_admin -d $restoreDatabase --no-owner --no-acl --exit-on-error $archive
    if ($LASTEXITCODE -ne 0) { throw 'pg_restore failed.' }

    $sourceCounts = (& docker exec -e "PGPASSWORD=$adminPassword" $container psql -U millos_admin -d $SourceDatabase -Atc 'SELECT (SELECT count(*) FROM tenants), (SELECT count(*) FROM equipment), (SELECT count(*) FROM production_records), (SELECT count(*) FROM breakdowns), (SELECT count(*) FROM shift_reports)')
    $restoreCounts = (& docker exec -e "PGPASSWORD=$adminPassword" $container psql -U millos_admin -d $restoreDatabase -Atc 'SELECT (SELECT count(*) FROM tenants), (SELECT count(*) FROM equipment), (SELECT count(*) FROM production_records), (SELECT count(*) FROM breakdowns), (SELECT count(*) FROM shift_reports)')
    if ($LASTEXITCODE -ne 0 -or $sourceCounts -ne $restoreCounts) { throw 'Restored row counts do not match source.' }
    $revision = (& docker exec -e "PGPASSWORD=$adminPassword" $container psql -U millos_admin -d $restoreDatabase -Atc 'SELECT version_num FROM alembic_version')
    if ($LASTEXITCODE -ne 0 -or -not $revision) { throw 'Restored migration revision is missing.' }
    $rls = (& docker exec -e "PGPASSWORD=$adminPassword" $container psql -U millos_admin -d $restoreDatabase -Atc "SELECT c.relrowsecurity AND c.relforcerowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname='equipment'")
    if ($LASTEXITCODE -ne 0 -or $rls -ne 't') { throw 'Equipment forced RLS was not restored.' }
    Write-Output "restore_verified database=$restoreDatabase revision=$revision row_counts_match=true equipment_forced_rls=true"
}
finally {
    if ($created -and $restoreDatabase -match '^millos_restore_[0-9a-f]{12}$') {
        & docker exec -e "PGPASSWORD=$adminPassword" $container dropdb -U millos_admin $restoreDatabase
    }
    if ($archive -match '^/tmp/millos_restore_[0-9a-f]{12}\.dump$') {
        & docker exec $container rm -f $archive
    }
}
