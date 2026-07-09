using SyntaxTool;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Data.OleDb;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

namespace TuDien
{
    [ComVisible(true)]
    public partial class Form1 : Form
    {
        LibOleDB.AccessDB db;

        public Form1()
        {
            InitializeComponent();
            db = new LibOleDB.AccessDB("db.accdb");
            wv.ObjectForScripting = this;               //đăng ký class mà lệnh JS trong wv sẽ đc trang bị thêm hàm
        }
        /// <summary>
        /// tập từ điển, load lên lưới, nhưng cho vào danh sách sẽ xử lý nhanh hơn
        /// không sử dụng kiểu dữ liệu Dictionary mà dùng myDic vì Key của mình trùng nhau
        /// </summary>
        List<myDic> Dic = new List<myDic>();
        /// <summary>
        /// hàm load từ điển
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void cmdLoadDic_Click(object sender, EventArgs e)
        {
            try
            {
                DataTable dbDictionary = db.GetDictionary();
                dgvDIC.DataSource = dbDictionary;
                dgvDIC.Columns[0].AutoSizeMode = DataGridViewAutoSizeColumnMode.AllCells;
                dgvDIC.Columns[1].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
                dgvDIC.Columns[2].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
                Dic.Clear();
                foreach (DataRow r in dbDictionary.Rows)
                {
                    string ids = r[0].ToString();
                    int id = (int)double.Parse(ids);
                    string value = (string)r[1];
                    myDic.Add(Dic, id, value);
                }
            }
            catch (Exception ex) { MessageBox.Show(ex.Message, "ERROR"); }
            //MessageBox.Show("Đã tải xong danh sách từ điển", "Thông báo");
        }

        /// <summary>
        /// hàm load các câu cần xử lý
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void cmdLoadSentence_Click(object sender, EventArgs e)
        {
            try
            {
                dgvSEN.Columns.Clear();
                DataTable dbSentence = db.GetSentence();
                dgvSEN.DataSource = dbSentence;

                if (dgvSEN.ColumnCount == 3)
                {
                    dgvSEN.Columns[2].Visible = false;
                    dgvSEN.Columns.Add("X1", "Kết quả xử lý");
                    dgvSEN.Columns.Add("X2", "Câu rút gọn");
                    dgvSEN.Columns.Add("X3", "Các từ không có trong từ điển");
                    dgvSEN.Columns[0].AutoSizeMode = DataGridViewAutoSizeColumnMode.AllCells;
                    //dataGridView2.Columns[1].AutoSizeMode = DataGridViewAutoSizeColumnMode.AllCells;
                    dgvSEN.Columns[3].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
                    dgvSEN.Columns[4].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
                    dgvSEN.Columns[5].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
                }
                //button2.Enabled = false;
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "ERROR");
            }
            //MessageBox.Show("Đã tải xong danh sách câu cần xử lý", "Thông báo");
        }

        /// <summary>
        /// hàm *đoạn code* xử lý 1 câu
        /// cho vào 1 luồng để xử lý song song với các luồng khác
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        void bg_do_work_xuly(object sender, DoWorkEventArgs e)
        {
            DataGridViewRow r = (DataGridViewRow)e.Argument; //lấy dòng đang xử lý

            string dau_vao_cu_phap = r.Cells[2].Value.ToString();   //lấy chuỗi cú pháp

            //phát sinh thừa 2 kí tự đầu, 2 kí tự cuối: bỏ đi
            //3:26 PM 27/06/2022
            dau_vao_cu_phap = dau_vao_cu_phap.Substring(2, dau_vao_cu_phap.Length - 4);

            string kqxl, ds_thua, kqrg;

            TachNode T = new TachNode();    //tạo đối tượng xử lý
            T.xuly(dau_vao_cu_phap, out ds_thua, out kqxl, out kqrg); //gọi hàm xử lý

            r.Cells[3].Value = kqxl;    //cập nhật kq xử lý đã thay thế lên dòng của datagridview
            r.Cells[4].Value = kqrg;
            r.Cells[5].Value = ds_thua; //cập nhật ds thừa lên dòng của datagridview
        }

        /// <summary>
        /// hàm thay thế các từ trong từ điển cho từng câu.
        /// có thể còn các từ thừa, là từ còn thiếu trong csdl
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void cmdXuLy_Click(object sender, EventArgs e)
        {
            //0 ID
            //1 RAW
            //2 SYNTAX HIDDEN
            //3 $
            //4 thừa []
            TachNode.Ignore = db.getIgnore();
            TachNode.Missing = db.GetMissingList();
            TachNode.Dic = Dic;

            foreach (DataGridViewRow r in dgvSEN.Rows)
            {
                using (BackgroundWorker bg = new BackgroundWorker())
                {
                    bg.DoWork += bg_do_work_xuly;
                    bg.RunWorkerAsync(r);
                }
            }
            //MessageBox.Show("Đã xử lý xong các câu", "Thông báo");
        }
        /// <summary>
        /// HÀM Lưu các từ còn thiếu vào csdl. bỏ qua các từ đã có sẵn trước đó
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void cmdSaveMiss_Click(object sender, EventArgs e)
        {
            if (TachNode.MissingAdd.Count > 0)
            {
                MessageBox.Show("Chuẩn bị Lưu thêm " + TachNode.MissingAdd.Count + " phần tử", "Thông báo");
                db.SaveMissingList(TachNode.MissingAdd);
                TachNode.MissingAdd.Clear();
            }
            else
            {
                MessageBox.Show("Không có phần tử nào cần lưu thêm!", "Thông báo");
            }
        }

        private void cmdDelMiss_Click(object sender, EventArgs e)
        {
            db.DELETE_MISSING();
        }

        private void cmdLoadSyn_Click(object sender, EventArgs e)
        {
            DataTable dt = db.GetSynonym();
            dgvSYN.DataSource = dt;
            dgvSYN.Columns[0].AutoSizeMode = DataGridViewAutoSizeColumnMode.DisplayedCells;
            dgvSYN.Columns[1].AutoSizeMode = DataGridViewAutoSizeColumnMode.DisplayedCells;
            dgvSYN.Columns[2].AutoSizeMode = DataGridViewAutoSizeColumnMode.DisplayedCells;
            dgvSYN.Columns[3].AutoSizeMode = DataGridViewAutoSizeColumnMode.DisplayedCells;
        }

        private void cmdLoadMiss_Click(object sender, EventArgs e)
        {
            DataTable dt = db.GetMissing();
            dgvMISS.DataSource = dt;
            dgvMISS.Columns[0].AutoSizeMode = DataGridViewAutoSizeColumnMode.AllCells;
            dgvMISS.Columns[1].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
            dgvMISS.Columns[2].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
        }

        private void addToSynonymToolStripMenuItem_Click(object sender, EventArgs e)
        {
            if (dgvMISS.SelectedRows.Count == 1 && dgvDIC.SelectedRows.Count == 1)
            {
                int id_dic = (int)dgvDIC.SelectedRows[0].Cells[0].Value;
                string dic = dgvDIC.SelectedRows[0].Cells[1].Value.ToString();
                string form = dgvDIC.SelectedRows[0].Cells[2].Value.ToString();
                string mis = dgvMISS.SelectedRows[0].Cells[1].Value.ToString();
                string msg = string.Format("'{0}' Synonym '{1}' ?", mis, dic);
                if (MessageBox.Show(msg, "Confirm Add Synonym?", MessageBoxButtons.OKCancel, MessageBoxIcon.Question) == DialogResult.OK)
                {
                    frmAdd f = new frmAdd();
                    f.syn = mis;
                    f.dic = dic;
                    f.form = form;
                    if (f.ADD_SYN() == DialogResult.OK)
                    {
                        //call db add syn
                        db.Add_SYN(f.syn, f.form, id_dic);
                    }
                }
            }
        }

        private void addToDicToolStripMenuItem_Click(object sender, EventArgs e)
        {
            if (dgvMISS.SelectedRows.Count == 1)
            {
                string mis = dgvMISS.SelectedRows[0].Cells[1].Value.ToString();
                string msg = string.Format("Add '{0}' to  Dictionary?", mis);
                if (MessageBox.Show(msg, "Confirm Add Dictionary?", MessageBoxButtons.OKCancel, MessageBoxIcon.Question) == DialogResult.OK)
                {
                    frmAdd f = new frmAdd();
                    f.dic = mis;
                    f.form = "";
                    if (f.ADD_DIC() == DialogResult.OK)
                    {
                        //call db add dic
                        db.Add_DIC(f.dic, f.form);
                    }
                }
            }
        }


        private void cmdCrawl_Click(object sender, EventArgs e)
        {
            wv.Navigate(txtURL.Text);
        }

        private void wv_DocumentCompleted(object sender, WebBrowserDocumentCompletedEventArgs e)
        {
            {
                //gọi hàm eval của js, để chạy đoạn lệnh JS trên bên trong webBrowser: sẽ crawl được data ^_^
                wv.Document.InvokeScript("eval",
                    new object[] { Properties.Resources.JavaScriptCrawData });
            }
        }

        /// <summary>
        /// hàm sẽ được js trong wv gọi tới
        /// </summary>
        /// <param name="msg"></param>
        /// 

        List<string> crawed = new List<string>();
        int cr_index = 0;
        public void CALL_BACK(string msg)
        {
            if (msg != null && msg != "" && msg.Trim() != "")
            {
                msg = msg.Trim().ToLower();
                if (!crawed.Contains(msg))
                {
                    crawed.Add(msg);
                    txtCrawlData.AppendText(string.Format("{0}: {1}", ++cr_index, msg));       //nối thêm msg vào txt chứa kq
                    txtCrawlData.AppendText("\r\n");    //thêm 1 dòng mới
                }
            }
        }
        public void CALL_BACK2(string msg)
        {
            MessageBox.Show(msg, "ALERT");
        }
        public void CALL_BACK3(string msg)
        {
            MessageBox.Show(msg, "ERROR");
        }

        private void cmdAdd2Dic_Click(object sender, EventArgs e)
        {
            int stt_progess = 0;
            int cr_added = 0;
            labelCr.Text = "";
            progressBarAddCr2Dic.Minimum = 0;
            progressBarAddCr2Dic.Maximum = crawed.Count;
            foreach (string w in crawed)
            {
                cr_added += db.Add_DIC_CR(w, "");
                progressBarAddCr2Dic.Value = ++stt_progess;
                labelCr.Text = string.Format("{0}/{1}", cr_added, stt_progess);
                Application.DoEvents(); //chống treo giao diện
            }
             MessageBox.Show("Thêm từ đã Crawl vào bảng DIC\r\nThêm được "+ cr_added.ToString() +" từ","Thông báo");
        }
              
        private void cmdClearCrawl_Click(object sender, EventArgs e)
        {
            cr_index = 0;
            labelCr.Text = "";
            progressBarAddCr2Dic.Value = 0;
            crawed.Clear();
            txtCrawlData.Clear();
        }
    }
}
