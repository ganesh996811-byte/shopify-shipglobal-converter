import streamlit as st
import pandas as pd
import re
from datetime import datetime
import io

# Set page configurations
st.set_page_config(
    page_title="Shopify to ShipGlobal CSV Converter",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling
st.markdown("""
<style>
    .main {
        background-color: #0f111a;
        color: #e6e6e6;
        font-family: 'Inter', sans-serif;
    }
    .stApp {
        background-color: #0f111a;
    }
    h1, h2, h3 {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    .reportview-container .main .block-container{
        padding-top: 2rem;
    }
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 2rem;
        font-weight: bold;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px rgba(50, 50, 93, 0.11), 0 1px 3px rgba(0, 0, 0, 0.08);
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 7px 14px rgba(50, 50, 93, 0.2), 0 3px 6px rgba(0, 0, 0, 0.1);
        color: #ffffff;
    }
    .css-1r6g72y {
        background-color: #1a1c24 !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: bold;
        color: #667eea;
    }
    div[data-testid="stMetricLabel"] {
        color: #a0aec0;
    }
    .card {
        background-color: #161925;
        border: 1px solid #2d3748;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- Configuration & Mapping Databases -----------------

COUNTRY_DIAL_CODES = {
    "US": "1",
    "CA": "1",
    "RO": "40",
    "FR": "33",
    "GB": "44",
    "AU": "61",
    "NL": "31",
    "GR": "30",
    "IN": "91",
    "NZ": "64",
    "DE": "49",
    "IE": "353",
    "IT": "39",
    "ES": "34"
}

# Direct lookup for overrides and exceptions
DIRECT_NAME_MAP = {
    "Baidyanath Vanga Bhasma": "Baidyanath Vanga powder",
    "Kerala Ayurveda Sapthasaram Kwath - 200ml": "Kerala Sapthasaram Kwath",
    "Birla Ayurveda Patolaadi Kashaayam": "Birla Patolaadi Kashaayam",
    "Kottakkal Arya Vaidyasala Dadimadi Ghritam - 150gm": "Kottakkal Dadimadi Ghritam",
    "Lord's Homeopathy Tone Up 5000 Drops": "Lord's Tone Up Drops",
    "Jiwadaya Netraprabha Ayurvedic Eye Drops": "Jiwadaya Netraprabha Eye Drops",
    "Bakson's Homeopathy Calendula Ointment": "Bakson's Calendula Ointment",
    "SBL Homeopathy Hepar Sulphur Dilution": "SBL Hepar Sulphur",
    "SBL Aconitum Napellus Dilution 1000 CH": "SBL Aconitum Napellus",
    "SBL Arsenicum Album Dilution 30 CH": "SBL Arsenicum Album",
    "SBL Homeopathy Eupatorium Perfoliatum Dilution 200 CH": "SBL Eupatorium Perfoliatum",
    "SBL Argentum Nitricum Dilution 200 CH": "SBL Argentum Nitricum",
    "SBL Sulphur Dilution 200 CH": "SBL Sulphur Dilution",
    "SBL Lachesis Dilution 200 CH": "SBL Lachesis",
    "SBL Causticum Dilution 200 CH": "SBL Causticum",
    "SBL Ignatia Amara Dilution 200 CH": "SBL Ignatia Amara",
    "Dr. Reckeweg Sabal Serrulata Mother Tincture Q": "Reckeweg Sabal Serrulata",
    "Kapiva Ayurveda Acne Ease Juice": "Krishna Pimple Care Juice"
}

# Catalog matching template-cleaned names to standard prices and HSNs
PRODUCT_CATALOG = {
    "Kerala Ksheerabala Thailam": {"price": 3.0, "hsn": "30049011"},
    "Atrimed Coolmelon Syrup": {"price": 1.0, "hsn": "30049011"},
    "Kottakkal Rajanyadi Churnam": {"price": 1.0, "hsn": "30049011"},
    "Avn Trayantyadi Kashayam": {"price": 1.0, "hsn": "30049011"},
    "Kerala Dhanwantharam Gulika": {"price": 2.0, "hsn": "30049011"},
    "Sitaram Guloochyadi Kashayam": {"price": 3.0, "hsn": "30049011"},
    "Baidyanath Vanga powder": {"price": 3.0, "hsn": "30049011"},
    "Kerala Sapthasaram Kwath": {"price": 5.0, "hsn": "30049011"},
    "Birla Patolaadi Kashaayam": {"price": 2.0, "hsn": "30049011"},
    "Kottakkal Dadimadi Ghritam": {"price": 6.0, "hsn": "30049011"},
    "Lord's Tone Up Drops": {"price": 10.0, "hsn": "30049014"},
    "Jiwadaya Netraprabha Eye Drops": {"price": 10.0, "hsn": "30049011"},
    "Bakson's Calendula Ointment": {"price": 15.0, "hsn": "30049014"},
    "SBL Hepar Sulphur": {"price": 5.0, "hsn": "30049014"},
    "SBL Aconitum Napellus": {"price": 2.0, "hsn": "30049014"},
    "SBL Arsenicum Album": {"price": 5.0, "hsn": "30049014"},
    "SBL Eupatorium Perfoliatum": {"price": 2.0, "hsn": "30049014"},
    "SBL Argentum Nitricum": {"price": 2.0, "hsn": "30049014"},
    "SBL Sulphur Dilution": {"price": 3.0, "hsn": "30049014"},
    "SBL Lachesis": {"price": 3.0, "hsn": "30049014"},
    "SBL Causticum": {"price": 6.0, "hsn": "30049014"},
    "SBL Ignatia Amara": {"price": 2.0, "hsn": "30049014"},
    "Reckeweg Sabal Serrulata": {"price": 12.0, "hsn": "30049014"},
    "Krishna Pimple Care Juice": {"price": 18.0, "hsn": "30049011"}
}

# ----------------- Helper Functions -----------------

def clean_product_name(name):
    """Clean product names to match ShipGlobal templates."""
    if not isinstance(name, str):
        return ""
    
    name_stripped = name.strip()
    
    # 1. Check direct override mapping first
    if name_stripped in DIRECT_NAME_MAP:
        return DIRECT_NAME_MAP[name_stripped]
    
    cleaned = name_stripped
    
    # 2. Strip standard suffixes using regex
    # Suffixes: " - 450 ML", " - 10gm", " - 200ml", " - 150gm", " - 100ml / 30CH", " - 25", " - 5 pack", etc.
    cleaned = re.sub(r'\s*-\s*\d+\s*(?:ML|gm|ml|g|pack|Counts|tabs|Tabs).*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*\(\s*\d+\s*(?:tabs|ml|gm|g).*?\)', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*/\s*Pills.*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*Dilution.*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*Mother\s*Tincture\s*Q.*', '', cleaned, flags=re.IGNORECASE)
    
    # 3. Strip specific brand/system keywords
    cleaned = re.sub(r'\bAyurveda\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bAyurvedic\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bHomeopathy\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bHomeopathic\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bArya Vaidyasala\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bArya Vaidya Sala\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bDr\.\s*Willmar\s*Schwabe\s*India\b', 'Schwabe', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bDr\.\s*Reckeweg\b', 'Reckeweg', cleaned, flags=re.IGNORECASE)
    
    # Clean up multi-spaces and leading/trailing spaces
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return cleaned

def format_phone(phone, country_code):
    """Format phone number according to country standard layout."""
    if not phone or pd.isna(phone):
        return ""
    
    # Extract digits only
    digits = "".join(filter(str.isdigit, str(phone)))
    if not digits:
        return str(phone)
    
    country = str(country_code).upper().strip()
    dial_code = COUNTRY_DIAL_CODES.get(country, "")
    
    # North America formatting (US/CA)
    if country in ["US", "CA"]:
        if len(digits) == 11 and digits.startswith("1"):
            digits = digits[1:]
        if len(digits) == 10:
            return f"+1 {digits[:3]}-{digits[3:6]}-{digits[6:]}"
        return f"+1 {digits}"
    
    # Romania formatting (+40 756 385 365)
    if country == "RO":
        if digits.startswith("40") and len(digits) > 9:
            digits = digits[2:]
        if len(digits) == 9:
            return f"+40 {digits[:3]} {digits[3:6]} {digits[6:]}"
        return f"+40 {digits}"
        
    # France formatting (+33 6 98 53 38 56)
    if country == "FR":
        if digits.startswith("33") and len(digits) > 9:
            digits = digits[2:]
        if len(digits) == 9:
            return f"+33 {digits[0]} {digits[1:3]} {digits[3:5]} {digits[5:7]} {digits[7:]}"
        return f"+33 {digits}"
        
    # General fallback prepending country code
    if dial_code:
        if digits.startswith(dial_code):
            return f"+{digits}"
        return f"+{dial_code} {digits}"
    
    return f"+{digits}"

def clean_zip(zip_code):
    """Clean zip code by stripping quotes and whitespace."""
    if not zip_code or pd.isna(zip_code):
        return ""
    zip_str = str(zip_code).strip()
    # Strip leading/trailing single quotes if present (common in csv exports)
    zip_str = zip_str.strip("'").strip('"')
    # Strip spacing
    zip_str = zip_str.replace(" ", "")
    return zip_str

def get_currency(country_code):
    """Automatically detect currency based on country code."""
    country = str(country_code).upper().strip()
    if country == "CA":
        return "CAD"
    elif country == "US":
        return "USD"
    elif country in ["RO", "FR", "NL", "GR", "DE", "IE", "IT", "ES", "FI", "BE", "AT", "PT"]:
        return "EUR"
    elif country == "AU":
        return "AUD"
    elif country == "NZ":
        return "NZD"
    elif country == "GB":
        return "GBP"
    return "USD"

def get_hsn_code(item_name):
    """Derive HSN code based on brand keywords."""
    name_lower = item_name.lower()
    homeopathic_brands = ["sbl", "reckeweg", "bakson", "schwabe", "lord's", "homeopathy", "homeopathic"]
    if any(brand in name_lower for brand in homeopathic_brands):
        return "30049014" # Homeopathic
    return "30049011" # Ayurvedic / Default

# ----------------- Application Core logic -----------------

st.title("✈️ Shopify to ShipGlobal CSV Converter")
st.markdown("Easily map, clean, and format your Shopify order export CSVs for direct bulk upload to ShipGlobal.")

# Sidebar Configuration Options
st.sidebar.header("⚙️ Converter Settings")

invoice_prefix = st.sidebar.text_input("Invoice No Prefix", value="EOPL/PM - ")
start_counter = st.sidebar.number_input("Starting Invoice Counter", min_value=1, value=1026, step=1)
invoice_date = st.sidebar.date_input("Invoice Date", value=datetime.today())

st.sidebar.markdown("---")
st.sidebar.subheader("📦 Package Defaults")
default_weight = st.sidebar.number_input("Weight (kg)", value=0.5, step=0.1)
default_length = st.sidebar.number_input("Length (cm)", value=1, step=1)
default_breadth = st.sidebar.number_input("Breadth (cm)", value=1, step=1)
default_height = st.sidebar.number_input("Height (cm)", value=1, step=1)

st.sidebar.markdown("---")
st.sidebar.subheader("💰 Product Fallbacks")
default_price = st.sidebar.number_input("Fallback Unit Price", value=5.0, step=1.0)
csb5_default = st.sidebar.selectbox("Default CSB5 Status", options=[1, 0], index=0)

# Main layout upload panel
uploaded_file = st.file_uploader("Upload Shopify Export CSV File", type=["csv"])

if uploaded_file is not None:
    try:
        # Read the uploaded CSV
        shopify_df = pd.read_csv(uploaded_file)
        
        # Check required columns from Shopify
        required_cols = [
            "Name", "Email", "Lineitem quantity", "Lineitem name", 
            "Shipping Name", "Shipping Address1", "Shipping Address2", 
            "Shipping Company", "Shipping City", "Shipping Zip", 
            "Shipping Province Name", "Shipping Country", "Shipping Phone"
        ]
        
        missing_cols = [col for col in required_cols if col not in shopify_df.columns]
        if missing_cols:
            st.error(f"Missing mandatory columns in uploaded CSV: {', '.join(missing_cols)}")
        else:
            # Sort Shopify dataframe by order name to group items
            shopify_df = shopify_df.sort_values(by="Name").reset_index(drop=True)
            
            # Step 1: Forward-fill shipping address details within each order
            # (since Shopify leaves subsequent line items with blank shipping info)
            address_fields = [
                "Shipping Name", "Shipping Address1", "Shipping Address2", 
                "Shipping Company", "Shipping City", "Shipping Zip", 
                "Shipping Province Name", "Shipping Country", "Shipping Phone"
            ]
            shopify_df[address_fields] = shopify_df.groupby("Name")[address_fields].ffill()
            shopify_df[address_fields] = shopify_df.groupby("Name")[address_fields].bfill() # just in case
            
            # Step 2: Filter out "Tip" items
            original_row_count = len(shopify_df)
            shopify_df = shopify_df[shopify_df["Lineitem name"].str.strip().str.lower() != "tip"]
            tips_removed = original_row_count - len(shopify_df)
            
            # Step 3: Build mapping lists
            unique_orders = shopify_df["Name"].unique()
            # Map order ID to sequential counter
            order_to_counter = {order: start_counter + idx for idx, order in enumerate(unique_orders)}
            
            shipglobal_rows = []
            
            for idx, row in shopify_df.iterrows():
                order_name = str(row["Name"])
                # Extract clean order number (removing '#' prefix if present for suffix of invoice)
                clean_order_num = order_name.lstrip('#')
                counter = order_to_counter[order_name]
                
                # Invoice reference construction
                invoice_no = f"{invoice_prefix}{counter}/{clean_order_num}"
                
                # Split shipping name at first space
                shipping_name = str(row["Shipping Name"]) if not pd.isna(row["Shipping Name"]) else ""
                name_parts = shipping_name.split(" ", 1)
                firstname = name_parts[0] if len(name_parts) > 0 else ""
                lastname = name_parts[1] if len(name_parts) > 1 else ""
                
                # Country code
                country = str(row["Shipping Country"]) if not pd.isna(row["Shipping Country"]) else ""
                
                # Determine service
                service = "ShipGlobal CA eCommerce Special" if country.upper() == "CA" else "ShipGlobal Direct"
                
                # Clean item name and look up catalog details
                original_item_name = str(row["Lineitem name"])
                cleaned_item_name = clean_product_name(original_item_name)
                
                # Lookup price and HSN
                item_price = default_price
                item_hsn = get_hsn_code(cleaned_item_name)
                
                if cleaned_item_name in PRODUCT_CATALOG:
                    item_price = PRODUCT_CATALOG[cleaned_item_name]["price"]
                    item_hsn = PRODUCT_CATALOG[cleaned_item_name]["hsn"]
                
                # Build mapping row
                mapped_row = {
                    "invoice_no": invoice_no,
                    "invoice_date": invoice_date.strftime("%Y-%m-%d"),
                    "order_reference": order_name,
                    "service": service,
                    "package_weight": default_weight,
                    "package_length": default_length,
                    "package_breadth": default_breadth,
                    "package_height": default_height,
                    "currency_code": get_currency(country),
                    "csb5_status": csb5_default,
                    "customer_shipping_firstname": firstname,
                    "customer_shipping_lastname": lastname,
                    "customer_shipping_mobile": format_phone(row["Shipping Phone"], country),
                    "customer_shipping_email": str(row["Email"]) if not pd.isna(row["Email"]) else "",
                    "customer_shipping_company": str(row["Shipping Company"]) if not pd.isna(row["Shipping Company"]) else "",
                    "customer_shipping_address": str(row["Shipping Address1"]) if not pd.isna(row["Shipping Address1"]) else "",
                    "customer_shipping_address_2": str(row["Shipping Address2"]) if not pd.isna(row["Shipping Address2"]) else "",
                    "customer_shipping_address_3": "",
                    "customer_shipping_city": str(row["Shipping City"]) if not pd.isna(row["Shipping City"]) else "",
                    "customer_shipping_postcode": clean_zip(row["Shipping Zip"]),
                    "customer_shipping_country_code": country,
                    "customer_shipping_state": str(row["Shipping Province Name"]) if not pd.isna(row["Shipping Province Name"]) else "",
                    "vendor_order_item_name": cleaned_item_name,
                    "vendor_order_item_sku": "",
                    "vendor_order_item_quantity": int(row["Lineitem quantity"]) if not pd.isna(row["Lineitem quantity"]) else 1,
                    "vendor_order_item_unit_price": item_price,
                    "vendor_order_item_hsn": item_hsn,
                    "vendor_order_item_tax_rate": 0,
                    "ioss_number": "",
                    "eori_number": "",
                    "vat_number": "",
                    "csbv5_limit_comfirmation": 1
                }
                shipglobal_rows.append(mapped_row)
            
            output_df = pd.DataFrame(shipglobal_rows)
            
            # --- Display KPI Metrics Dashboard ---
            st.subheader("📊 Processing Summary")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Unique Orders", len(unique_orders))
            with col2:
                st.metric("Total Line Items", len(output_df))
            with col3:
                st.metric("Tips Filtered Out", tips_removed)
            with col4:
                # Country breakdown summary
                country_counts = output_df["customer_shipping_country_code"].value_counts().to_dict()
                country_summary = ", ".join([f"{k}: {v}" for k, v in country_counts.items()])
                st.metric("Country Breakdown", len(country_counts), help=country_summary)
            
            # --- Interactive Editor Section ---
            st.subheader("✏️ Review & Edit Data")
            st.markdown(
                "Verify and tweak mapped fields directly in the table below. "
                "Any modifications will be captured in the final downloaded CSV."
            )
            
            # Define column configurations for clean representation in data editor
            column_config = {
                "invoice_no": st.column_config.TextColumn("Invoice No", required=True),
                "invoice_date": st.column_config.TextColumn("Invoice Date", required=True),
                "order_reference": st.column_config.TextColumn("Order Ref", disabled=True),
                "service": st.column_config.SelectboxColumn("Service Tier", options=["ShipGlobal CA eCommerce Special", "ShipGlobal Direct"]),
                "package_weight": st.column_config.NumberColumn("Weight (kg)", step=0.1),
                "package_length": st.column_config.NumberColumn("Length (cm)", step=1),
                "package_breadth": st.column_config.NumberColumn("Breadth (cm)", step=1),
                "package_height": st.column_config.NumberColumn("Height (cm)", step=1),
                "currency_code": st.column_config.SelectboxColumn("Currency", options=["USD", "CAD", "EUR", "AUD", "NZD", "GBP"]),
                "csb5_status": st.column_config.SelectboxColumn("CSB5 Status", options=[0, 1]),
                "customer_shipping_firstname": st.column_config.TextColumn("First Name"),
                "customer_shipping_lastname": st.column_config.TextColumn("Last Name"),
                "customer_shipping_mobile": st.column_config.TextColumn("Mobile Phone"),
                "customer_shipping_email": st.column_config.TextColumn("Email"),
                "customer_shipping_company": st.column_config.TextColumn("Company"),
                "customer_shipping_address": st.column_config.TextColumn("Address 1"),
                "customer_shipping_address_2": st.column_config.TextColumn("Address 2"),
                "customer_shipping_address_3": st.column_config.TextColumn("Address 3"),
                "customer_shipping_city": st.column_config.TextColumn("City"),
                "customer_shipping_postcode": st.column_config.TextColumn("Postcode"),
                "customer_shipping_country_code": st.column_config.TextColumn("Country"),
                "customer_shipping_state": st.column_config.TextColumn("State"),
                "vendor_order_item_name": st.column_config.TextColumn("Item Name"),
                "vendor_order_item_sku": st.column_config.TextColumn("SKU"),
                "vendor_order_item_quantity": st.column_config.NumberColumn("Qty", min_value=1, step=1),
                "vendor_order_item_unit_price": st.column_config.NumberColumn("Unit Price", step=0.1),
                "vendor_order_item_hsn": st.column_config.TextColumn("HSN Code"),
                "vendor_order_item_tax_rate": st.column_config.NumberColumn("Tax Rate", step=0.1),
                "ioss_number": st.column_config.TextColumn("IOSS"),
                "eori_number": st.column_config.TextColumn("EORI"),
                "vat_number": st.column_config.TextColumn("VAT"),
                "csbv5_limit_comfirmation": st.column_config.SelectboxColumn("CSBV5 Confirmation", options=[0, 1])
            }
            
            edited_df = st.data_editor(
                output_df,
                column_config=column_config,
                width="stretch",
                num_rows="dynamic"
            )
            
            # --- CSV Export and Download Section ---
            st.subheader("📥 Export compliant ShipGlobal CSV")
            
            # Convert edited dataframe back to CSV bytes
            csv_buffer = io.StringIO()
            edited_df.to_csv(csv_buffer, index=False)
            csv_bytes = csv_buffer.getvalue().encode('utf-8')
            
            # Format filename using current timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
            filename = f"shipglobal_upload_{timestamp}.csv"
            
            st.download_button(
                label="Download ShipGlobal Bulk CSV",
                data=csv_bytes,
                file_name=filename,
                mime="text/csv"
            )
            st.success(f"Successfully processed! Click the button above to download your compliant CSV ({len(edited_df)} rows).")
            
    except Exception as e:
        st.error(f"Error parsing Shopify CSV: {str(e)}")
        st.info("Please make sure you uploaded a valid Shopify Export file.")
