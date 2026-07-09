using System;
using System.Collections.Generic;
using System.Data;
using System.Data.OleDb;
using System.Text;
using System.Windows.Forms;

namespace LibOleDB
{

    public class AccessDB : OleDB
    {
        public AccessDB(string AccessFile, string pw = "")
            : base(string.Format("Provider=Microsoft.ACE.OLEDB.12.0;Data Source={0};Jet OLEDB:Database Password={1};", AccessFile, pw))
        {
        }

        public DataTable GetDictionary()
        {
            string sql = "Q_Dictionary";
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                cm.CommandType = CommandType.StoredProcedure;
                return Query(cm);
            }
        }

        public DataTable GetSynonym()
        {
            string sql = "Q_Synonym";
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                cm.CommandType = CommandType.StoredProcedure;
                return Query(cm);
            }
        }

        public DataTable GetSentence()
        {
            string sql = "Q_Sentence";
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                cm.CommandType = CommandType.StoredProcedure;
                return Query(cm);
            }
        }

        public DataTable GetMissing()
        {
            string sql = "Q_Missing";
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                cm.CommandType = CommandType.StoredProcedure;
                return Query(cm);
            }
        }

        public List<string> getIgnore()
        {
            string sql = "Q_Ignore";
            DataTable dt;
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                cm.CommandType = CommandType.StoredProcedure;
                dt = Query(cm);
            }
            List<string> Ignore = new List<string>();
            if (dt != null && dt.Rows.Count > 0)
                foreach (DataRow r in dt.Rows)
                    Ignore.Add(r["Ignore"].ToString().ToLower());
            return Ignore;
        }

        public List<string> GetMissingList()
        {
            DataTable dt = GetMissing();
            List<string> AppendList = new List<string>();
            if (dt != null && dt.Rows.Count > 0)
                foreach (DataRow r in dt.Rows)
                {
                    string item = r["missing"].ToString().ToLower();
                    if (!AppendList.Contains(item))
                        AppendList.Add(item);
                }
            return AppendList;
        }

        int getMaxIDMissing()
        {
            int id = 0;
            try
            {
                string sql = "SELECT MAX(ID) from [missing]";
                id = (int)this.Scalar(sql);
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
            return id;
        }
        
        public void SaveMissingList(List<string> AppendList)
        {
            int stt = getMaxIDMissing();
            int dem = 0;
            string items = "";
            foreach (string item in AppendList)
            {
                try
                {
                    stt++;
                    string sql = "insert into [missing]([ID],[missing])values(@ID,@item)";
                    using (OleDbCommand cm = new OleDbCommand(sql))
                    {
                        cm.Parameters.Add("@ID", OleDbType.Integer).Value = stt;
                        cm.Parameters.Add("@item", OleDbType.VarChar, 100).Value = item;
                        dem += this.RunSQL(cm);
                    }
                    items += item + ", ";
                }
                catch (Exception ex)
                {
                    MessageBox.Show(ex.Message, "ERROR");
                }
                Application.DoEvents();
            }
            MessageBox.Show("Đã thêm được " + dem + " từ vào tập MISSING\r\n" + items, "THÔNG BÁO");
        }
        int getMaxIdSynonym()
        {
            int id = 0;
            try
            {
                string sql = "SELECT MAX(ID) from [Synonym]";
                id = (int)this.Scalar(sql);
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
            return id;
        }

        int getMaxIdDictionary()
        {
            int id = 0;
            try
            {
                string sql = "SELECT MAX(ID) from [Dictionary]";
                id = (int)this.Scalar(sql);
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
            return id;
        }
        public void Add_SYN(string syn_Words, string syn_form, int ID_DIC)
        {
            try
            {
                int id = getMaxIdSynonym() + 1;
                string sql = "insert into Synonym(ID,ID_DIC,Words,Form)values(@ID,@ID_DIC,@Words,@Form)";
                using (OleDbCommand cm = new OleDbCommand(sql))
                {
                    cm.Parameters.Add("@ID", OleDbType.Integer).Value = id;
                    cm.Parameters.Add("@ID_DIC", OleDbType.Integer).Value = ID_DIC;
                    cm.Parameters.Add("@Words", OleDbType.VarChar, 255).Value = syn_Words;
                    cm.Parameters.Add("@Form", OleDbType.VarChar, 255).Value = syn_form;
                    int n = this.RunSQL(cm);
                    MessageBox.Show("Đã thêm được " + n + " bản ghi", "Thông báo");
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
        }
        public void DELETE_MISSING()
        {
            try
            {
                string sql = "Q_DELETE_MISSING";
                using (OleDbCommand cm = new OleDbCommand(sql))
                {
                    cm.CommandType = CommandType.StoredProcedure;
                    int n = this.RunSQL(cm);
                    MessageBox.Show("Đã xóa được " + n + " bản ghi", "Thông báo");
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
        }

        public void Add_DIC(string dic, string form)
        {
            try
            {
                int id = getMaxIdDictionary() + 1;
                string sql = "insert into Dictionary(ID,Words,Form)values(@ID,@Words,@Form)";
                using (OleDbCommand cm = new OleDbCommand(sql))
                {
                    cm.Parameters.Add("@ID", OleDbType.Integer).Value = id;
                    cm.Parameters.Add("@Words", OleDbType.VarChar, 255).Value = dic;
                    cm.Parameters.Add("@Form", OleDbType.VarChar, 255).Value = form;
                    int n = this.RunSQL(cm);
                    MessageBox.Show("Đã thêm được " + n + " bản ghi", "Thông báo");
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
        }

        public int Add_DIC_CR(string dic, string form)
        {
            try
            {
                string sql_check = "select * from Dictionary where Words=@Words";
                using (OleDbCommand cm = new OleDbCommand(sql_check))
                {
                    cm.Parameters.Add("@Words", OleDbType.VarChar, 255).Value = dic;
                    DataTable dt = this.Query(cm);
                    if(dt!=null && dt.Rows.Count > 0)
                    {
                        //tìm thấy có trước rồi
                        return 0;
                    }
                }

                int id = getMaxIdDictionary() + 1;

                string sql = "insert into Dictionary(ID,Words,Form)values(@ID,@Words,@Form) ";
                using (OleDbCommand cm = new OleDbCommand(sql))
                {
                    cm.Parameters.Add("@ID", OleDbType.Integer).Value = id;
                    cm.Parameters.Add("@Words", OleDbType.VarChar, 255).Value = dic;
                    cm.Parameters.Add("@Form", OleDbType.VarChar, 255).Value = form;
                    int n = this.RunSQL(cm);
                    return n;
                }
            }
            catch //(Exception ex)
            {
                //MessageBox.Show(ex.Message, "ERROR");
            }
            return 0;
        }
    }
}
