# libraries
library(tidyverse)
library(ggplot2)
library(patchwork)

# load
enso <- read.csv("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/enso/ENSO.csv") 
enso <- enso[ , colSums(is.na(enso)) == 0]

# correct weird roni month naming
season_to_month <- c(DJF = 1, JFM = 2, FMA = 3, MAM = 4, AMJ = 5, MJJ = 6,JJA = 7, JAS = 8, ASO = 9, SON = 10, OND = 11, NDJ = 12)
enso <- enso %>% mutate(
    month_num = season_to_month[Months],
    Date      = as.Date(paste(Year, month_num, "15", sep = "-")))

# Create shading layers enso
enso <- enso %>% mutate(
    el_nino_fill = ifelse(RONI >= 0.5, RONI, 0.5),   # fill from 0.5 up
    la_nina_fill = ifelse(RONI <= -0.5, RONI, -0.5), # fill from -0.5 down
    el_nino_base = 0.5,
    la_nina_base = -0.5)

enso <- enso %>% mutate(
  positive_fill = ifelse(NPGO >= 0.5, NPGO, 0.5),   # fill from 0.5 up
  negative_fill = ifelse(NPGO <= -0.5, NPGO, -0.5)) # fill from -0.5 down


# Create shading layers pdo
enso <- enso %>% mutate(
  warm_phase_fill = ifelse(PDO > 0, PDO, 0),   # fill from 0.5 up
  cool_phase_fill = ifelse(PDO < 0, PDO, 0), # fill from -0.5 down
  warm_phase_base = 0,
  cool_phase_base = 0)

# plot enso
enso_plot<-ggplot(enso, aes(x = Date, y = RONI)) +
  geom_ribbon(aes(ymin = el_nino_base, ymax = el_nino_fill, fill = "El Niño"), alpha = 0.7) + # El Niño shading (red-orange, RONI >= 0.5)
  geom_ribbon(aes(ymin = la_nina_fill, ymax = la_nina_base, fill = "La Niña"), alpha = 0.7) + # La Niña shading (sky blue, RONI <= -0.5)
  scale_fill_manual(name   = NULL,values = c("El Niño" = "#E8541A", "La Niña" = "#56B4E9")) +
  
  geom_line(color = "grey20", linewidth = 0.5) +
  
  geom_hline(yintercept = 0,    color = "grey40", linewidth = 0.4, linetype = "solid") + # lines
  geom_hline(yintercept =  0.5, color = "#E8541A", linewidth = 0.3, linetype = "dashed") + # el nino line
  geom_hline(yintercept = -0.5, color = "#56B4E9", linewidth = 0.3, linetype = "dashed") + # la nina line
  
  labs(x=NULL,y="ENSO Index (RONI)") +
  scale_x_date(date_breaks = "1 year", date_labels = "%Y", expand = c(0.01, 0)) +
  scale_y_continuous(breaks = scales::breaks_width(1)) +
  theme_classic(base_size = 13) +
  theme(
    axis.text.x = element_blank(),
    panel.grid.major.y = element_line(color = "grey90", linewidth = 0.3))
# plot pdo
pdo_plot <- ggplot(enso, aes(x = Date, y = PDO)) +
  geom_ribbon(aes(ymin = warm_phase_base, ymax = warm_phase_fill, fill = "Warm"), alpha = 0.7) + # warm phase shading
  geom_ribbon(aes(ymin = cool_phase_fill, ymax = cool_phase_base, fill = "Cool"), alpha = 0.7) + # cool phase shading
  scale_fill_manual(name   = NULL,values = c("Warm" = "#E8541A", "Cool" = "#56B4E9"), breaks = c("Warm","Cool")) +
  
  geom_line(color = "grey20", linewidth = 0.5) +
  
  labs(x=NULL,y="PDO Index") +
  scale_x_date(date_breaks = "1 year", date_labels = "%Y", expand = c(0.01, 0)) +
  scale_y_continuous(breaks = scales::breaks_width(1)) +
  theme_classic(base_size = 13) +
  theme(
    axis.text.x = element_blank(),
    panel.grid.major.y = element_line(color = "grey90", linewidth = 0.3))

# plot npgo
npgo_plot<-ggplot(enso, aes(x = Date, y = NPGO)) +
  geom_ribbon(aes(ymin = el_nino_base, ymax = positive_fill, fill = "+"), alpha = 0.7) + 
  geom_ribbon(aes(ymin = negative_fill, ymax = la_nina_base, fill = "-"), alpha = 0.7) + 
  scale_fill_manual(name   = NULL,values = c("+" = "#E8541A", "-" = "#56B4E9"), breaks = c("+","-")) +
  
  geom_line(color = "grey20", linewidth = 0.5) +
  
  geom_hline(yintercept = 0,    color = "grey40", linewidth = 0.4, linetype = "solid") + # lines
  geom_hline(yintercept =  0.5, color = "#E8541A", linewidth = 0.3, linetype = "dashed") + # el nino line
  geom_hline(yintercept = -0.5, color = "#56B4E9", linewidth = 0.3, linetype = "dashed") + # la nina line
  
  labs(x=NULL,y="NPGO Index") +
  scale_x_date(date_breaks = "1 year", date_labels = "%Y", expand = c(0.01, 0)) +
  scale_y_continuous(breaks = scales::breaks_width(1)) +
  theme_classic(base_size = 13) +
  theme(
    axis.text.x   = element_text(angle = 45, hjust = 1),
    panel.grid.major.y = element_line(color = "grey90", linewidth = 0.3))

# final plot
final_plot<-enso_plot / pdo_plot / npgo_plot

# save
ggsave("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/enso_pdo_plot.png", plot = final_plot,width = 10, height = 8, dpi = 300)
