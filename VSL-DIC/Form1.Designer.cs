namespace TuDien
{
    partial class Form1
    {
        /// <summary>
        /// Required designer variable.
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// Clean up any resources being used.
        /// </summary>
        /// <param name="disposing">true if managed resources should be disposed; otherwise, false.</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows Form Designer generated code

        /// <summary>
        /// Required method for Designer support - do not modify
        /// the contents of this method with the code editor.
        /// </summary>
        private void InitializeComponent()
        {
            this.components = new System.ComponentModel.Container();
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(Form1));
            this.dgvDIC = new System.Windows.Forms.DataGridView();
            this.cmdLoadDic = new System.Windows.Forms.Button();
            this.dgvSEN = new System.Windows.Forms.DataGridView();
            this.cmdLoadSentence = new System.Windows.Forms.Button();
            this.cmdXuLy = new System.Windows.Forms.Button();
            this.splitContainer1 = new System.Windows.Forms.SplitContainer();
            this.splitContainer2 = new System.Windows.Forms.SplitContainer();
            this.dgvSYN = new System.Windows.Forms.DataGridView();
            this.cmdLoadSyn = new System.Windows.Forms.Button();
            this.cmdLoadMiss = new System.Windows.Forms.Button();
            this.cmdDelMiss = new System.Windows.Forms.Button();
            this.dgvMISS = new System.Windows.Forms.DataGridView();
            this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
            this.addToSynonymToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
            this.addToDicToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
            this.cmdSaveMiss = new System.Windows.Forms.Button();
            this.tabControl1 = new System.Windows.Forms.TabControl();
            this.tabPage1 = new System.Windows.Forms.TabPage();
            this.tabPage2 = new System.Windows.Forms.TabPage();
            this.tabPage3 = new System.Windows.Forms.TabPage();
            this.richTextBox1 = new System.Windows.Forms.RichTextBox();
            this.tabPage4 = new System.Windows.Forms.TabPage();
            this.progressBarAddCr2Dic = new System.Windows.Forms.ProgressBar();
            this.cmdClearCrawl = new System.Windows.Forms.Button();
            this.cmdAdd2Dic = new System.Windows.Forms.Button();
            this.wv = new System.Windows.Forms.WebBrowser();
            this.label1 = new System.Windows.Forms.Label();
            this.txtCrawlData = new System.Windows.Forms.TextBox();
            this.txtURL = new System.Windows.Forms.TextBox();
            this.cmdCrawl = new System.Windows.Forms.Button();
            this.toolTip1 = new System.Windows.Forms.ToolTip(this.components);
            this.labelCr = new System.Windows.Forms.Label();
            ((System.ComponentModel.ISupportInitialize)(this.dgvDIC)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.dgvSEN)).BeginInit();
            this.splitContainer1.Panel1.SuspendLayout();
            this.splitContainer1.Panel2.SuspendLayout();
            this.splitContainer1.SuspendLayout();
            this.splitContainer2.Panel1.SuspendLayout();
            this.splitContainer2.Panel2.SuspendLayout();
            this.splitContainer2.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.dgvSYN)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.dgvMISS)).BeginInit();
            this.contextMenuStrip1.SuspendLayout();
            this.tabControl1.SuspendLayout();
            this.tabPage1.SuspendLayout();
            this.tabPage2.SuspendLayout();
            this.tabPage3.SuspendLayout();
            this.tabPage4.SuspendLayout();
            this.SuspendLayout();
            // 
            // dgvDIC
            // 
            this.dgvDIC.AllowUserToAddRows = false;
            this.dgvDIC.AllowUserToDeleteRows = false;
            this.dgvDIC.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.dgvDIC.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.dgvDIC.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            this.dgvDIC.Location = new System.Drawing.Point(3, 46);
            this.dgvDIC.MultiSelect = false;
            this.dgvDIC.Name = "dgvDIC";
            this.dgvDIC.ReadOnly = true;
            this.dgvDIC.RowHeadersWidth = 51;
            this.dgvDIC.RowTemplate.Height = 24;
            this.dgvDIC.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.dgvDIC.Size = new System.Drawing.Size(249, 418);
            this.dgvDIC.TabIndex = 1;
            // 
            // cmdLoadDic
            // 
            this.cmdLoadDic.Location = new System.Drawing.Point(3, 3);
            this.cmdLoadDic.Name = "cmdLoadDic";
            this.cmdLoadDic.Size = new System.Drawing.Size(134, 37);
            this.cmdLoadDic.TabIndex = 0;
            this.cmdLoadDic.Text = "1. Load Dictionary";
            this.toolTip1.SetToolTip(this.cmdLoadDic, "Tải danh sách từ điển");
            this.cmdLoadDic.UseVisualStyleBackColor = true;
            this.cmdLoadDic.Click += new System.EventHandler(this.cmdLoadDic_Click);
            // 
            // dgvSEN
            // 
            this.dgvSEN.AllowUserToAddRows = false;
            this.dgvSEN.AllowUserToDeleteRows = false;
            this.dgvSEN.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.dgvSEN.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.dgvSEN.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            this.dgvSEN.Location = new System.Drawing.Point(6, 49);
            this.dgvSEN.Name = "dgvSEN";
            this.dgvSEN.ReadOnly = true;
            this.dgvSEN.RowHeadersWidth = 51;
            this.dgvSEN.RowTemplate.Height = 24;
            this.dgvSEN.Size = new System.Drawing.Size(860, 416);
            this.dgvSEN.TabIndex = 3;
            // 
            // cmdLoadSentence
            // 
            this.cmdLoadSentence.Location = new System.Drawing.Point(6, 6);
            this.cmdLoadSentence.Name = "cmdLoadSentence";
            this.cmdLoadSentence.Size = new System.Drawing.Size(174, 37);
            this.cmdLoadSentence.TabIndex = 0;
            this.cmdLoadSentence.Text = "1. Load Sentence";
            this.cmdLoadSentence.UseVisualStyleBackColor = true;
            this.cmdLoadSentence.Click += new System.EventHandler(this.cmdLoadSentence_Click);
            // 
            // cmdXuLy
            // 
            this.cmdXuLy.Location = new System.Drawing.Point(186, 6);
            this.cmdXuLy.Name = "cmdXuLy";
            this.cmdXuLy.Size = new System.Drawing.Size(174, 37);
            this.cmdXuLy.TabIndex = 1;
            this.cmdXuLy.Text = "2. Process Sentence";
            this.cmdXuLy.UseVisualStyleBackColor = true;
            this.cmdXuLy.Click += new System.EventHandler(this.cmdXuLy_Click);
            // 
            // splitContainer1
            // 
            this.splitContainer1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.splitContainer1.FixedPanel = System.Windows.Forms.FixedPanel.Panel1;
            this.splitContainer1.Location = new System.Drawing.Point(3, 3);
            this.splitContainer1.Name = "splitContainer1";
            // 
            // splitContainer1.Panel1
            // 
            this.splitContainer1.Panel1.Controls.Add(this.dgvDIC);
            this.splitContainer1.Panel1.Controls.Add(this.cmdLoadDic);
            // 
            // splitContainer1.Panel2
            // 
            this.splitContainer1.Panel2.Controls.Add(this.splitContainer2);
            this.splitContainer1.Size = new System.Drawing.Size(863, 467);
            this.splitContainer1.SplitterDistance = 255;
            this.splitContainer1.TabIndex = 5;
            // 
            // splitContainer2
            // 
            this.splitContainer2.Dock = System.Windows.Forms.DockStyle.Fill;
            this.splitContainer2.FixedPanel = System.Windows.Forms.FixedPanel.Panel1;
            this.splitContainer2.Location = new System.Drawing.Point(0, 0);
            this.splitContainer2.Name = "splitContainer2";
            // 
            // splitContainer2.Panel1
            // 
            this.splitContainer2.Panel1.Controls.Add(this.dgvSYN);
            this.splitContainer2.Panel1.Controls.Add(this.cmdLoadSyn);
            // 
            // splitContainer2.Panel2
            // 
            this.splitContainer2.Panel2.Controls.Add(this.cmdLoadMiss);
            this.splitContainer2.Panel2.Controls.Add(this.cmdDelMiss);
            this.splitContainer2.Panel2.Controls.Add(this.dgvMISS);
            this.splitContainer2.Size = new System.Drawing.Size(604, 467);
            this.splitContainer2.SplitterDistance = 267;
            this.splitContainer2.TabIndex = 0;
            // 
            // dgvSYN
            // 
            this.dgvSYN.AllowUserToAddRows = false;
            this.dgvSYN.AllowUserToDeleteRows = false;
            this.dgvSYN.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.dgvSYN.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.dgvSYN.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            this.dgvSYN.Location = new System.Drawing.Point(3, 46);
            this.dgvSYN.MultiSelect = false;
            this.dgvSYN.Name = "dgvSYN";
            this.dgvSYN.ReadOnly = true;
            this.dgvSYN.RowHeadersWidth = 51;
            this.dgvSYN.RowTemplate.Height = 24;
            this.dgvSYN.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.dgvSYN.Size = new System.Drawing.Size(261, 416);
            this.dgvSYN.TabIndex = 1;
            // 
            // cmdLoadSyn
            // 
            this.cmdLoadSyn.Location = new System.Drawing.Point(3, 3);
            this.cmdLoadSyn.Name = "cmdLoadSyn";
            this.cmdLoadSyn.Size = new System.Drawing.Size(134, 37);
            this.cmdLoadSyn.TabIndex = 0;
            this.cmdLoadSyn.Text = "2. Load Synonym";
            this.toolTip1.SetToolTip(this.cmdLoadSyn, "Đọc danh sách các từ đồng nghĩa trong database");
            this.cmdLoadSyn.UseVisualStyleBackColor = true;
            this.cmdLoadSyn.Click += new System.EventHandler(this.cmdLoadSyn_Click);
            // 
            // cmdLoadMiss
            // 
            this.cmdLoadMiss.Location = new System.Drawing.Point(3, 3);
            this.cmdLoadMiss.Name = "cmdLoadMiss";
            this.cmdLoadMiss.Size = new System.Drawing.Size(134, 37);
            this.cmdLoadMiss.TabIndex = 0;
            this.cmdLoadMiss.Text = "3. Load Missing";
            this.toolTip1.SetToolTip(this.cmdLoadMiss, "Tải các từ trong tập Missing từ database");
            this.cmdLoadMiss.UseVisualStyleBackColor = true;
            this.cmdLoadMiss.Click += new System.EventHandler(this.cmdLoadMiss_Click);
            // 
            // cmdDelMiss
            // 
            this.cmdDelMiss.Location = new System.Drawing.Point(139, 3);
            this.cmdDelMiss.Name = "cmdDelMiss";
            this.cmdDelMiss.Size = new System.Drawing.Size(134, 37);
            this.cmdDelMiss.TabIndex = 1;
            this.cmdDelMiss.Text = "4. Delete Missing";
            this.toolTip1.SetToolTip(this.cmdDelMiss, "Xóa các từ đã có trong Dictionary hoặc trong Synonym");
            this.cmdDelMiss.UseVisualStyleBackColor = true;
            this.cmdDelMiss.Click += new System.EventHandler(this.cmdDelMiss_Click);
            // 
            // dgvMISS
            // 
            this.dgvMISS.AllowUserToAddRows = false;
            this.dgvMISS.AllowUserToDeleteRows = false;
            this.dgvMISS.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.dgvMISS.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            this.dgvMISS.ContextMenuStrip = this.contextMenuStrip1;
            this.dgvMISS.Location = new System.Drawing.Point(3, 46);
            this.dgvMISS.MultiSelect = false;
            this.dgvMISS.Name = "dgvMISS";
            this.dgvMISS.ReadOnly = true;
            this.dgvMISS.RowHeadersWidth = 51;
            this.dgvMISS.RowTemplate.Height = 24;
            this.dgvMISS.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.dgvMISS.Size = new System.Drawing.Size(325, 416);
            this.dgvMISS.TabIndex = 2;
            // 
            // contextMenuStrip1
            // 
            this.contextMenuStrip1.ImageScalingSize = new System.Drawing.Size(20, 20);
            this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.addToSynonymToolStripMenuItem,
            this.addToDicToolStripMenuItem});
            this.contextMenuStrip1.Name = "contextMenuStrip1";
            this.contextMenuStrip1.Size = new System.Drawing.Size(197, 52);
            // 
            // addToSynonymToolStripMenuItem
            // 
            this.addToSynonymToolStripMenuItem.Name = "addToSynonymToolStripMenuItem";
            this.addToSynonymToolStripMenuItem.Size = new System.Drawing.Size(196, 24);
            this.addToSynonymToolStripMenuItem.Text = "Add to Synonym";
            this.addToSynonymToolStripMenuItem.Click += new System.EventHandler(this.addToSynonymToolStripMenuItem_Click);
            // 
            // addToDicToolStripMenuItem
            // 
            this.addToDicToolStripMenuItem.Name = "addToDicToolStripMenuItem";
            this.addToDicToolStripMenuItem.Size = new System.Drawing.Size(196, 24);
            this.addToDicToolStripMenuItem.Text = "Add to Dictionary";
            this.addToDicToolStripMenuItem.Click += new System.EventHandler(this.addToDicToolStripMenuItem_Click);
            // 
            // cmdSaveMiss
            // 
            this.cmdSaveMiss.Location = new System.Drawing.Point(366, 6);
            this.cmdSaveMiss.Name = "cmdSaveMiss";
            this.cmdSaveMiss.Size = new System.Drawing.Size(174, 37);
            this.cmdSaveMiss.TabIndex = 2;
            this.cmdSaveMiss.Text = "3. Save Missing";
            this.cmdSaveMiss.UseVisualStyleBackColor = true;
            this.cmdSaveMiss.Click += new System.EventHandler(this.cmdSaveMiss_Click);
            // 
            // tabControl1
            // 
            this.tabControl1.Controls.Add(this.tabPage1);
            this.tabControl1.Controls.Add(this.tabPage2);
            this.tabControl1.Controls.Add(this.tabPage3);
            this.tabControl1.Controls.Add(this.tabPage4);
            this.tabControl1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.tabControl1.Location = new System.Drawing.Point(0, 0);
            this.tabControl1.Name = "tabControl1";
            this.tabControl1.SelectedIndex = 0;
            this.tabControl1.Size = new System.Drawing.Size(877, 502);
            this.tabControl1.TabIndex = 8;
            // 
            // tabPage1
            // 
            this.tabPage1.Controls.Add(this.splitContainer1);
            this.tabPage1.Location = new System.Drawing.Point(4, 25);
            this.tabPage1.Name = "tabPage1";
            this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
            this.tabPage1.Size = new System.Drawing.Size(869, 473);
            this.tabPage1.TabIndex = 0;
            this.tabPage1.Text = "Dictionary";
            this.tabPage1.UseVisualStyleBackColor = true;
            // 
            // tabPage2
            // 
            this.tabPage2.Controls.Add(this.dgvSEN);
            this.tabPage2.Controls.Add(this.cmdSaveMiss);
            this.tabPage2.Controls.Add(this.cmdLoadSentence);
            this.tabPage2.Controls.Add(this.cmdXuLy);
            this.tabPage2.Location = new System.Drawing.Point(4, 25);
            this.tabPage2.Name = "tabPage2";
            this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
            this.tabPage2.Size = new System.Drawing.Size(869, 473);
            this.tabPage2.TabIndex = 1;
            this.tabPage2.Text = "Sentence";
            this.tabPage2.UseVisualStyleBackColor = true;
            // 
            // tabPage3
            // 
            this.tabPage3.Controls.Add(this.richTextBox1);
            this.tabPage3.Location = new System.Drawing.Point(4, 25);
            this.tabPage3.Name = "tabPage3";
            this.tabPage3.Padding = new System.Windows.Forms.Padding(3);
            this.tabPage3.Size = new System.Drawing.Size(869, 473);
            this.tabPage3.TabIndex = 2;
            this.tabPage3.Text = "Help";
            this.tabPage3.UseVisualStyleBackColor = true;
            // 
            // richTextBox1
            // 
            this.richTextBox1.BackColor = System.Drawing.Color.White;
            this.richTextBox1.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.richTextBox1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.richTextBox1.Location = new System.Drawing.Point(3, 3);
            this.richTextBox1.Name = "richTextBox1";
            this.richTextBox1.ReadOnly = true;
            this.richTextBox1.Size = new System.Drawing.Size(863, 467);
            this.richTextBox1.TabIndex = 0;
            this.richTextBox1.Text = "Nguyễn Thị Bích Điệp  - Xây dựng kho ngữ liệu Ngôn ngữ kí hiệu Việt Nam\nDate crea" +
    "te project: Oct 2020\n\nQuy Trình:\n1.\n2.\n3.\n4....";
            // 
            // tabPage4
            // 
            this.tabPage4.Controls.Add(this.labelCr);
            this.tabPage4.Controls.Add(this.progressBarAddCr2Dic);
            this.tabPage4.Controls.Add(this.cmdClearCrawl);
            this.tabPage4.Controls.Add(this.cmdAdd2Dic);
            this.tabPage4.Controls.Add(this.wv);
            this.tabPage4.Controls.Add(this.label1);
            this.tabPage4.Controls.Add(this.txtCrawlData);
            this.tabPage4.Controls.Add(this.txtURL);
            this.tabPage4.Controls.Add(this.cmdCrawl);
            this.tabPage4.Location = new System.Drawing.Point(4, 25);
            this.tabPage4.Name = "tabPage4";
            this.tabPage4.Padding = new System.Windows.Forms.Padding(3);
            this.tabPage4.Size = new System.Drawing.Size(869, 473);
            this.tabPage4.TabIndex = 3;
            this.tabPage4.Text = "Crawl Data";
            this.tabPage4.UseVisualStyleBackColor = true;
            // 
            // progressBarAddCr2Dic
            // 
            this.progressBarAddCr2Dic.Anchor = ((System.Windows.Forms.AnchorStyles)(((System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.progressBarAddCr2Dic.Location = new System.Drawing.Point(274, 436);
            this.progressBarAddCr2Dic.Name = "progressBarAddCr2Dic";
            this.progressBarAddCr2Dic.Size = new System.Drawing.Size(462, 29);
            this.progressBarAddCr2Dic.TabIndex = 7;
            // 
            // cmdClearCrawl
            // 
            this.cmdClearCrawl.Anchor = ((System.Windows.Forms.AnchorStyles)((System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right)));
            this.cmdClearCrawl.Location = new System.Drawing.Point(742, 434);
            this.cmdClearCrawl.Name = "cmdClearCrawl";
            this.cmdClearCrawl.Size = new System.Drawing.Size(119, 33);
            this.cmdClearCrawl.TabIndex = 6;
            this.cmdClearCrawl.Text = "Clear Crawled";
            this.cmdClearCrawl.UseVisualStyleBackColor = true;
            this.cmdClearCrawl.Click += new System.EventHandler(this.cmdClearCrawl_Click);
            // 
            // cmdAdd2Dic
            // 
            this.cmdAdd2Dic.Anchor = ((System.Windows.Forms.AnchorStyles)((System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left)));
            this.cmdAdd2Dic.Location = new System.Drawing.Point(8, 434);
            this.cmdAdd2Dic.Name = "cmdAdd2Dic";
            this.cmdAdd2Dic.Size = new System.Drawing.Size(191, 33);
            this.cmdAdd2Dic.TabIndex = 5;
            this.cmdAdd2Dic.Text = "Save Crawled to Dictionary";
            this.cmdAdd2Dic.UseVisualStyleBackColor = true;
            this.cmdAdd2Dic.Click += new System.EventHandler(this.cmdAdd2Dic_Click);
            // 
            // wv
            // 
            this.wv.IsWebBrowserContextMenuEnabled = false;
            this.wv.Location = new System.Drawing.Point(456, 159);
            this.wv.MinimumSize = new System.Drawing.Size(20, 20);
            this.wv.Name = "wv";
            this.wv.ScriptErrorsSuppressed = true;
            this.wv.Size = new System.Drawing.Size(184, 141);
            this.wv.TabIndex = 4;
            this.wv.Visible = false;
            this.wv.DocumentCompleted += new System.Windows.Forms.WebBrowserDocumentCompletedEventHandler(this.wv_DocumentCompleted);
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Location = new System.Drawing.Point(8, 12);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(40, 17);
            this.label1.TabIndex = 0;
            this.label1.Text = "URL:";
            // 
            // txtCrawlData
            // 
            this.txtCrawlData.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.txtCrawlData.Location = new System.Drawing.Point(8, 41);
            this.txtCrawlData.Multiline = true;
            this.txtCrawlData.Name = "txtCrawlData";
            this.txtCrawlData.ScrollBars = System.Windows.Forms.ScrollBars.Both;
            this.txtCrawlData.Size = new System.Drawing.Size(853, 388);
            this.txtCrawlData.TabIndex = 3;
            // 
            // txtURL
            // 
            this.txtURL.Anchor = ((System.Windows.Forms.AnchorStyles)(((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.txtURL.Location = new System.Drawing.Point(54, 9);
            this.txtURL.Name = "txtURL";
            this.txtURL.Size = new System.Drawing.Size(729, 22);
            this.txtURL.TabIndex = 1;
            this.txtURL.Text = "https://tudienngonngukyhieu.com/tu-ngu-theo-bang-chu-cai?char=a";
            // 
            // cmdCrawl
            // 
            this.cmdCrawl.Anchor = ((System.Windows.Forms.AnchorStyles)((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right)));
            this.cmdCrawl.Location = new System.Drawing.Point(789, 6);
            this.cmdCrawl.Name = "cmdCrawl";
            this.cmdCrawl.Size = new System.Drawing.Size(72, 29);
            this.cmdCrawl.TabIndex = 2;
            this.cmdCrawl.Text = "Crawl";
            this.cmdCrawl.UseVisualStyleBackColor = true;
            this.cmdCrawl.Click += new System.EventHandler(this.cmdCrawl_Click);
            // 
            // labelCr
            // 
            this.labelCr.Anchor = ((System.Windows.Forms.AnchorStyles)((System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left)));
            this.labelCr.AutoSize = true;
            this.labelCr.Location = new System.Drawing.Point(205, 442);
            this.labelCr.Name = "labelCr";
            this.labelCr.Size = new System.Drawing.Size(0, 17);
            this.labelCr.TabIndex = 8;
            // 
            // Form1
            // 
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.None;
            this.ClientSize = new System.Drawing.Size(877, 502);
            this.Controls.Add(this.tabControl1);
            this.Icon = ((System.Drawing.Icon)(resources.GetObject("$this.Icon")));
            this.Name = "Form1";
            this.Text = "VSL Corpus";
            ((System.ComponentModel.ISupportInitialize)(this.dgvDIC)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.dgvSEN)).EndInit();
            this.splitContainer1.Panel1.ResumeLayout(false);
            this.splitContainer1.Panel2.ResumeLayout(false);
            this.splitContainer1.ResumeLayout(false);
            this.splitContainer2.Panel1.ResumeLayout(false);
            this.splitContainer2.Panel2.ResumeLayout(false);
            this.splitContainer2.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.dgvSYN)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.dgvMISS)).EndInit();
            this.contextMenuStrip1.ResumeLayout(false);
            this.tabControl1.ResumeLayout(false);
            this.tabPage1.ResumeLayout(false);
            this.tabPage2.ResumeLayout(false);
            this.tabPage3.ResumeLayout(false);
            this.tabPage4.ResumeLayout(false);
            this.tabPage4.PerformLayout();
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.DataGridView dgvDIC;
        private System.Windows.Forms.Button cmdLoadDic;
        private System.Windows.Forms.DataGridView dgvSEN;
        private System.Windows.Forms.Button cmdLoadSentence;
        private System.Windows.Forms.Button cmdXuLy;
        private System.Windows.Forms.SplitContainer splitContainer1;
        private System.Windows.Forms.Button cmdSaveMiss;
        private System.Windows.Forms.Button cmdDelMiss;
        private System.Windows.Forms.TabControl tabControl1;
        private System.Windows.Forms.TabPage tabPage1;
        private System.Windows.Forms.TabPage tabPage2;
        private System.Windows.Forms.SplitContainer splitContainer2;
        private System.Windows.Forms.DataGridView dgvSYN;
        private System.Windows.Forms.DataGridView dgvMISS;
        private System.Windows.Forms.Button cmdLoadSyn;
        private System.Windows.Forms.Button cmdLoadMiss;
        private System.Windows.Forms.ToolTip toolTip1;
        private System.Windows.Forms.ContextMenuStrip contextMenuStrip1;
        private System.Windows.Forms.ToolStripMenuItem addToSynonymToolStripMenuItem;
        private System.Windows.Forms.ToolStripMenuItem addToDicToolStripMenuItem;
        private System.Windows.Forms.TabPage tabPage3;
        private System.Windows.Forms.RichTextBox richTextBox1;
        private System.Windows.Forms.TabPage tabPage4;
        private System.Windows.Forms.TextBox txtURL;
        private System.Windows.Forms.Button cmdCrawl;
        private System.Windows.Forms.TextBox txtCrawlData;
        private System.Windows.Forms.Label label1;
        private System.Windows.Forms.WebBrowser wv;
        private System.Windows.Forms.Button cmdAdd2Dic;
        private System.Windows.Forms.Button cmdClearCrawl;
        private System.Windows.Forms.ProgressBar progressBarAddCr2Dic;
        private System.Windows.Forms.Label labelCr;
    }
}

