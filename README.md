# database_local

# Local DB setup 

## requirements 
python 
local postgresSQL instance 


/database_local/.env : file with the following properties.

PGHOST=localhost
PGPORT=5432
PGUSER=postgres
PGPASSWORD=postgres
PGDATABASE=startorbench



## running  
run```python3 db_setup.py```
run```python3 db_seed.py```

## Workflow of script 
makes connection to db -> finds "sql" folder -> manually set a sequence for the scripts to run i.e. db creation first -> schemas with child dependents -> rest of schemas -> local seeds


## File Structure

/sql 
    /db/     -- creation of database and any permission scopes 
    /schema/ -- schema files to be created ( schemas with dependents must be noted )
    /seeds/  -- local seeds with dummy data 


## troubleshooting

* do you have a local instance of Postgres running? 
* do you have a .env file and is it setup correctly? 
* are all language requirements met? i.e. is your python library out of date (node)


