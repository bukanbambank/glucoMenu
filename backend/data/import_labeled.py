import csv
import sqlite3
from pathlib import Path

# Paths
DATA_DIR = Path(__file__).resolve().parent
CSV_PATH = DATA_DIR / "tkpi_labeled.csv"
DB_PATH = DATA_DIR / "glucomenu.db"
SCHEMA_PATH = DATA_DIR / "schema.sql"

def main():
    if not CSV_PATH.exists():
        print(f"Error: {CSV_PATH} not found.")
        return
        
    print(f"Reading {CSV_PATH}...")
    rows = []
    with open(CSV_PATH, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            # Convert numeric types
            for col in ['energi_kkal', 'protein_g', 'lemak_g', 'karbohidrat_g', 'serat_g', 'natrium_mg']:
                if row[col]:
                    try:
                        row[col] = float(row[col])
                    except ValueError:
                        row[col] = None
                else:
                    row[col] = None
                    
            if not row['kategori_menu']:
                row['kategori_menu'] = None
            if not row['tag_filter']:
                row['tag_filter'] = None
                
            if row['porsi_default_gram']:
                row['porsi_default_gram'] = int(float(row['porsi_default_gram']))
            if row['is_complete']:
                row['is_complete'] = int(float(row['is_complete']))
                
            # Enforce Tunggal rule
            if row['kategori_menu'] in ('makanan_pokok', 'sumber_protein', 'camilan', 'sayur') and 'tunggal' in str(row['jenis_pangan']).lower():
                row['is_complete'] = 0
                
            rows.append(row)
            
    print(f"Loaded {len(rows)} rows from CSV. Updating database {DB_PATH}...")
    
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Run schema if needed
    if SCHEMA_PATH.exists():
        # Do not execute full schema which might create tables, just ensure we update
        pass
        
    cur.executemany(
        """
        INSERT INTO foods (
            kode_bahan, nama_bahan, kelompok_pangan, jenis_pangan,
            energi_kkal, protein_g, lemak_g, karbohidrat_g, serat_g, natrium_mg,
            kategori_menu, porsi_default_gram, tag_filter, is_complete
        ) VALUES (
            :kode_bahan, :nama_bahan, :kelompok_pangan, :jenis_pangan,
            :energi_kkal, :protein_g, :lemak_g, :karbohidrat_g, :serat_g, :natrium_mg,
            :kategori_menu, :porsi_default_gram, :tag_filter, :is_complete
        )
        ON CONFLICT(kode_bahan) DO UPDATE SET
            nama_bahan=excluded.nama_bahan,
            kelompok_pangan=excluded.kelompok_pangan,
            jenis_pangan=excluded.jenis_pangan,
            energi_kkal=excluded.energi_kkal,
            protein_g=excluded.protein_g,
            lemak_g=excluded.lemak_g,
            karbohidrat_g=excluded.karbohidrat_g,
            serat_g=excluded.serat_g,
            natrium_mg=excluded.natrium_mg,
            kategori_menu=excluded.kategori_menu,
            porsi_default_gram=excluded.porsi_default_gram,
            tag_filter=excluded.tag_filter,
            is_complete=excluded.is_complete
        """,
        rows
    )
    
    con.commit()
    count = cur.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    con.close()
    
    print(f"Success! Inserted {count} rows into the foods table.")

if __name__ == "__main__":
    main()
