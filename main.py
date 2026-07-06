from pathlib import Path
from python import db_fresh, db_setup, data_fetch, nfl_data_cleaning, db_seed
def main():
    db_fresh.main()
    db_setup.main()
    data_fetch.main()
    nfl_data_cleaning.main()
    db_seed.main()

if __name__ == '__main__':
    main()