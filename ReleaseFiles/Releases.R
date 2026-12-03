#Get release times for each species and create a csv with all the release times for each year so 10 files for each species
# Load library
library("MarineTides")
library(stringr)
library(lunar)
library(lutz)
library(tidyr)
library(lubridate)
library(suntools)
library(tibble)
library(dplyr)
library(jmastats)
library(data.table)

#load in coordinates and timezone differences
setwd("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/species_release/ReleasePoints")
hawaiirelease<-read.csv("HawaiiReleaseFinal.csv", stringsAsFactors=F)
hawaiirelease<- hawaiirelease[!is.na(hawaiirelease$lat), ]
southrelease<-read.csv("SouthReleaseFinal.csv", stringsAsFactors=F)
westrelease<-read.csv("WestReleaseFinal.csv", stringsAsFactors=F)

#load in tidal height data for places without noaa bouys
#Japan
Ishigaki<-read.csv("Ishigaki_hourly_tides.csv", stringsAsFactors=F) # for lat 24
Naha<-read.csv("Naha_hourly_tide.csv", stringsAsFactors=F)  #for lat 26-27.4
Naze<-read.csv("Naze_hourly_tides.csv", stringsAsFactors=F) #for lat 27.6-28.9
Nishinoomote<-read.csv("Nishinoomote_hourly_tides.csv", stringsAsFactors=F) #for lat 29-31
#Philippines
SPhilippines<-read.csv("CurrimaoNorthPhilippines_hourly_tides.csv", stringsAsFactors=F) #for lat 8-15
NPhilippines<-read.csv("LegaspiPhilippines_hourly_tides.csv", stringsAsFactors=F) #for lat 20
#Indonesia 
Indonesia<-read.csv("BitungIndonesia_hourly_tides.csv", stringsAsFactors=F) # for all indonesia
#Taiwan/China - mainland china has no public tidal data so either use taiwan or just remove from everything
NTaiwan<-read.csv("KeelungTaiwanNorth_hourlytides.csv", stringsAsFactors=F)  # for lat 21-24
STaiwan<-read.csv("KaohsiungTaiwanSouth_hourlytides.csv", stringsAsFactors=F) #for lat 25-28

########################################################################################################
#Caranx melampygus: Apr-Nov, peak May-August; 18-6 (0,3,6,18,21); all lunar phases
########################################################################################################
  
#for dates: once a day (at 18) unless it is May-August then all times within 18-6
#release 50 on off times and 50 on peak times (adds up to 250/day)
  #repeat for each timezone
  #get april release times
  start_date <- as.POSIXct("2001-04-01 18:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-04-30 18:00:00", tz = "UTC") 
  list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
  
  #get peak release months for midnight
  start_date <- as.POSIXct("2001-05-01 00:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-08-31 00:00:00", tz = "UTC") 
  list_of_days2 <- seq(from = start_date, to = end_date, by = "day")
  
  #get peak release months for 3am
  start_date <- as.POSIXct("2001-05-01 03:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-08-31 03:00:00", tz = "UTC") 
  list_of_days3 <- seq(from = start_date, to = end_date, by = "day")
  
  #get peak release months for 6am
  start_date <- as.POSIXct("2001-05-01 06:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-08-31 06:00:00", tz = "UTC") 
  list_of_days4 <- seq(from = start_date, to = end_date, by = "day")
  
  #get peak release months for 6pm
  start_date <- as.POSIXct("2001-05-01 18:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-08-31 18:00:00", tz = "UTC") 
  list_of_days5 <- seq(from = start_date, to = end_date, by = "day")
  
  #get peak release months for 9pm
  start_date <- as.POSIXct("2001-05-01 21:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-08-31 21:00:00", tz = "UTC") 
  list_of_days6 <- seq(from = start_date, to = end_date, by = "day")
  
  #get release times for september to november
  start_date <- as.POSIXct("2001-09-01 18:00:00", tz = "UTC")
  end_date <- as.POSIXct("2001-11-30 18:00:00", tz = "UTC") 
  list_of_days7 <- seq(from = start_date, to = end_date, by = "day")
  
  #merge all times together
  lists_days<-c(list_of_days1,list_of_days2,list_of_days3,list_of_days4,list_of_days5,list_of_days6,list_of_days7)
  #convert to seconds from
  lists_days_inseconds<-as.numeric(lists_days)
  
  #repeat times for all coordinates
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(hawaiirelease$lat, hawaiirelease$lon, hawaiirelease$island,hawaiirelease$timezone,hawaiirelease$time.diff, sep = ",")
  hawaiireleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  hawaiireleasetimes2<- hawaiireleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",")   #separate back out because I can't figure out better cleaner code
  hawaiireleasetimes2$time.diff<-as.numeric(hawaiireleasetimes2$time.diff) #make sure numeric
  hawaiireleasetimes2$Var2<-as.numeric(hawaiireleasetimes2$Var2) #make sure numeric
  hawaiireleasetimes2$release_time<-hawaiireleasetimes2$Var2-hawaiireleasetimes2$time.diff #get the time for each timezone
  hawaiireleasetimes2$numberparticles<-50
  write.csv(hawaiireleasetimes2,"caranx_releasefromhawaii_2001.csv") #print file for each year
 
########################################################################################################
#Acanthurus nigrofuscus: Nov-Dec; on days with afternoon ebb tides from 12-18; all lunar phases
########################################################################################################
  #tide stations: 
    #South release
    #Howland Island = Howland Island
    #Baker Island = Howland Island
    #Johnston = Johnston Atoll
    #Kiribati = Christmas Island
    #Kingman = Palmyra Island
    #Palmyra = Palmyra Island
    #Marshall Islands = Majuro Atoll
    #Micronesia = CHUUK, MOEN ISLAND
    #Wake Island = Wake Island, Pacific Ocean
  
    #West Release
    #China = see below, use N taiwan tides
    #Guam  = Pago Bay, Guam
    #South of Guam = Pago Bay, Guam
    #Indonesia = see below, use tides from Bitung from GLOSS data
    #Japan = see below, use several GLOSS stations by latitudes
    #Palau = Malakal Harbor, Palau Island
    #Northern Mariana Islands = Saipan Harbor, Saipan Island
    #Philippines = see below, use 2 GLOSS stations by latitudes
    #Taiwan = see below, use 2 GLOSS stations by latitudes
  
    #Hawaii Release
    #Big Island = Hilo, HI
    #Maui Nui = Kahului, Kahului Harbor
    #Oahu = Honolulu
    #Kauai = Nawiliwili
    #NWHI = Sand Island, Midway Islands
  #times given are in local time zone with accurate area codes so it automatically converts to utc when using numeric
  
  #function to check for overlap with an afternoon ebb tide
  get_overlap_lubridate <- function(start_time, end_time) {
    #set 12-18 time window on the same day as the input
    target_interval_start <- update(start_time, hour = 12, minute = 0, second = 0) #12
    target_interval_end <- update(start_time, hour = 18, minute = 0, second = 0) #18
    target_interval <- interval(target_interval_start, target_interval_end) #make as interval
    #make actual tide times as interval
    input_interval <- interval(start_time, end_time)
    #check overlap
    checkoverlap<-int_overlaps(input_interval, target_interval)
    if(checkoverlap==TRUE){
      #get overlap
      overlap_interval <- intersect(target_interval, input_interval) #overlap
      overlap_start <- int_start(overlap_interval) #beginning of overlap
      overlap_end <- int_end(overlap_interval) #end of overlap
      # get release time which is halfway of the interval
      release <- overlap_start + (overlap_end - overlap_start) / 2
      return(release)
    }
  }
  
  #function for each year and tide station
  Acanthurus_nigrofuscus<-function(tidalstation,starttime,endtime,year,place,coord,coord_name){
    subordinate_tide = tide_level(tidalstation,
                                  start_date = starttime,
                                  end_date = endtime,
                                  data_interval = "high-low",
                                  tide_unit = "meters",
                                  verbose = TRUE)
    hightides<- which(subordinate_tide$tide_type == "H") #get indexes of high tides
    #if last index is the last row remove
    lasthigh<-hightides[length(hightides)] #get last high tide
    lastrow<-length(subordinate_tide$tide_type) #get length of tides
    if (lasthigh==lastrow){
      hightides <- hightides[-length(hightides)] #remove last high tide if it is the last tide in the years
    }
    releasedays<-c() #empty vector for release days
    #get release time 2 hr after high tide for days with afternoon high tides
    for (i in 1:length(hightides)){
      start_time1 = subordinate_tide$tide_time[hightides[i]] #get high tide
      end_time1 = subordinate_tide$tide_time[hightides[i]+1] #get low tide
      release<-get_overlap_lubridate(start_time = start_time1,end_time = end_time1) #is there overlap
      releasedays<-c(releasedays,release) #save release time
    }
    releasedays_inseconds<-as.numeric(releasedays) #convert to seconds
    #subset by region that tides are relevant for
    southrelease_subset<-coord[coord$island==coord_name,]
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff) #make sure numeric
    annoyingtimes2$Var2<-as.numeric(annoyingtimes2$Var2) #make sure numeric
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Anigrofuscus_",place,"_",year,".csv",sep = "")) #print file for each tidal region
  }
  
  Acanthurus_nigrofuscus2<-function(tidalstation,starttime,endtime,year,place,coord,coord_name1,coord_name2){
    subordinate_tide = tide_level(tidalstation,
                                  start_date = starttime,
                                  end_date = endtime,
                                  data_interval = "high-low",
                                  tide_unit = "meters",
                                  verbose = TRUE)
    hightides<- which(subordinate_tide$tide_type == "H") #get indexes of high tides
    #if last index is the last row remove
    lasthigh<-hightides[length(hightides)] #get last high tide
    lastrow<-length(subordinate_tide$tide_type) #get length of tides
    if (lasthigh==lastrow){
      hightides <- hightides[-length(hightides)] #remove last high tide if it is the last tide in the years
    }
    releasedays<-c() #empty vector for release days
    #get release time 2 hr after high tide for days with afternoon high tides
    for (i in 1:length(hightides)){
      start_time1 = subordinate_tide$tide_time[hightides[i]] #get high tide
      end_time1 = subordinate_tide$tide_time[hightides[i]+1] #get low tide
      release<-get_overlap_lubridate(start_time = start_time1,end_time = end_time1) #is there overlap
      releasedays<-c(releasedays,release) #save release time
    }
    releasedays_inseconds<-as.numeric(releasedays) #convert to seconds
    #subset by region that tides are relevant for
    southrelease_subset<-coord[coord$island==coord_name1 | coord$island==coord_name2,]
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff) #make sure numeric
    annoyingtimes2$Var2<-as.numeric(annoyingtimes2$Var2) #make sure numeric
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Anigrofuscus_",place,"_",year,".csv",sep = "")) #print file for each tidal region
  }
  
  Acanthurus_nigrofuscus(tidalstation="Sand Island, Midway Islands",
                         starttime="2002-11-01",
                         endtime="2002-12-31",
                         year="2002",
                         place="NWHI",
                         coord=hawaiirelease,
                         coord_name="NWHI")
  
  Acanthurus_nigrofuscus2(tidalstation="Nawiliwili",
                         starttime="2002-11-01",
                         endtime="2002-12-31",
                         year="2002",
                         place="KauaiNiihau",
                         coord=hawaiirelease,
                         coord_name1="Kauai",
                         coord_name2="Niihau")
   ###### code for countries Japan, China, Phillipines, Indonesia to get sea level data from GLOSS csv data files
  #Japan = Naha GLOSS station #81
    #Ishigaki for lat 24; Naha for lat 26-27.4; Naze for lat 27.6-28.9; Nishinoomote for lat 29-31
  #China = use NTaiwan tides
  #Taiwan = use
    #use STaiwan for lat 21-24 and NTaiwan for lat 25-28
  #Phillipines
    # use SPhilippines for lat 8-15; use NPhilippines for lat 20
  #Indonesia = use Bitung 
  
  #function to check for overlap with an afternoon ebb tide
  get_overlap_lubridate <- function(start_time, end_time) {
    #set 12-18 time window on the same day as the input
    target_interval_start <- update(start_time, hour = 12, minute = 0, second = 0) #12
    target_interval_end <- update(start_time, hour = 18, minute = 0, second = 0) #18
    target_interval <- interval(target_interval_start, target_interval_end) #make as interval
    #make actual tide times as interval
    input_interval <- interval(start_time, end_time)
    #check overlap
    checkoverlap<-int_overlaps(input_interval, target_interval)
    if(checkoverlap==TRUE){
      #get overlap
      overlap_interval <- intersect(target_interval, input_interval) #overlap
      overlap_start <- int_start(overlap_interval) #beginning of overlap
      overlap_end <- int_end(overlap_interval) #end of overlap
      # get release time which is halfway of the interval
      release <- overlap_start + (overlap_end - overlap_start) / 2
      return(release)
    }
  }
  #function for getting data using gloss tides
  glosstides<-function(location,model_year,timediff_seconds,coord_name,place){
  colnames(location)<-c("year","month","day","hour","height") #rename columns
  location <- subset(location, year %in% model_year) #subset years of interest
  location<- subset(location, month %in% c(11:12)) #subset months of interest
  location$time <- datetime_posixct_lubridate <- make_datetime(location$year, location$month, location$day, location$hour, 0, 0, tz = "UTC") #get the times (GLOSS data is in UTC)
  location <- location[order(location$time), ] #order by time
  #get local max and min for high and low tides
  location_peaks <- location %>%
    mutate(
      tide = case_when(
        height > lag(height) & height >= lead(height) ~ "H",
        height < lag(height) & height <= lead(height) ~ "L",
        TRUE ~ NA_character_
      )
    ) %>%
    filter(!is.na(tide))
  location_peaks$localtime<-location_peaks$time+timediff_seconds #convert to local time
  location_peaks <- location_peaks[order(location_peaks$localtime), ] #make sure still ordered by time
  location_peaks$localday <- as.Date(location_peaks$localtime) #make column of each day
  location_peaks$localhour<-format(location_peaks$localtime, format = "%H") #make column of each hour
  hightides<- which(location_peaks$tide == "H") #get indexes of high tides
  #if last index is the last row remove
  lasthigh<-hightides[length(hightides)] #get last high tide
  lastrow<-length(location_peaks$tide) #get length of tides
  if (lasthigh==lastrow){
    hightides <- hightides[-length(hightides)] #remove last high tide if it is the last tide in the years
  }
  releasedays<-c() #empty vector for release days
  #get release time 2 hr after high tide for days with afternoon high tides
  for (i in 1:length(hightides)){
      start_time1 = location_peaks$localtime[hightides[i]] #get high tide
      end_time1 = location_peaks$localtime[hightides[i]+1] #get low tide
      release<-get_overlap_lubridate(start_time = start_time1,end_time = end_time1) #is there overlap
      releasedays<-c(releasedays,release) #save release time
  }
  #convert to seconds
  releasedays_inseconds<-as.numeric(releasedays)
  #subset by region that tides are relevant for
  westrelease_subset<-westrelease[westrelease$island==coord_name,]
  
  #repeat times for all coordinates
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(westrelease_subset$lat, westrelease_subset$lon, westrelease_subset$island,westrelease_subset$timezone,westrelease_subset$time.diff, sep = ",")
  annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
  annoyingtimes2<- annoyingtimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff) #make sure numeric
  annoyingtimes2$Var2<-as.numeric(annoyingtimes2$Var2) #make sure numeric
  annoyingtimes2$release_time<-annoyingtimes2$time.diff-annoyingtimes2$Var2 #get the time for each timezone
  annoyingtimes2$numberparticles<-250
  write.csv(annoyingtimes2,paste("Anigrofuscus_",place,"_",model_year,".csv",sep = "")) #print file for each tidal region
  }
  
  glosstideslat<-function(location,model_year,timediff_seconds,coord_name,place,minlat,maxlat){
    colnames(location)<-c("year","month","day","hour","height") #rename columns
    location <- subset(location, year %in% model_year) #subset years of interest
    location<- subset(location, month %in% c(11:12)) #subset months of interest
    location$time <- datetime_posixct_lubridate <- make_datetime(location$year, location$month, location$day, location$hour, 0, 0, tz = "UTC") #get the times (GLOSS data is in UTC)
    location <- location[order(location$time), ] #order by time
    #get local max and min for high and low tides
    location_peaks <- location %>%
      mutate(
        tide = case_when(
          height > lag(height) & height >= lead(height) ~ "H",
          height < lag(height) & height <= lead(height) ~ "L",
          TRUE ~ NA_character_
        )
      ) %>%
      filter(!is.na(tide))
    location_peaks$localtime<-location_peaks$time+timediff_seconds #convert to local time
    location_peaks <- location_peaks[order(location_peaks$localtime), ] #make sure still ordered by time
    location_peaks$localday <- as.Date(location_peaks$localtime) #make column of each day
    location_peaks$localhour<-format(location_peaks$localtime, format = "%H") #make column of each hour
    hightides<- which(location_peaks$tide == "H") #get indexes of high tides
    #if last index is the last row remove
    lasthigh<-hightides[length(hightides)] #get last high tide
    lastrow<-length(location_peaks$tide) #get length of tides
    if (lasthigh==lastrow){
      hightides <- hightides[-length(hightides)] #remove last high tide if it is the last tide in the years
    }
    releasedays<-c() #empty vector for release days
    #get release time 2 hr after high tide for days with afternoon high tides
    for (i in 1:length(hightides)){
      start_time1 = location_peaks$localtime[hightides[i]] #get high tide
      end_time1 = location_peaks$localtime[hightides[i]+1] #get low tide
      release<-get_overlap_lubridate(start_time = start_time1,end_time = end_time1) #is there overlap
      releasedays<-c(releasedays,release) #save release time
    }
    #convert to seconds
    releasedays_inseconds<-as.numeric(releasedays)
    #subset by region that tides are relevant for
    westrelease_subset<-westrelease[westrelease$island==coord_name,]
    westrelease_subset <- westrelease_subset %>%
      filter(lat >= minlat, lat <= maxlat)
    
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(westrelease_subset$lat, westrelease_subset$lon, westrelease_subset$island,westrelease_subset$timezone,westrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff) #make sure numeric
    annoyingtimes2$Var2<-as.numeric(annoyingtimes2$Var2) #make sure numeric
    annoyingtimes2$release_time<-annoyingtimes2$time.diff-annoyingtimes2$Var2 #get the time for each timezone
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Anigrofuscus_",place,"_",model_year,".csv",sep = "")) #print file for each tidal region
  }
  
  glosstides(location=Indonesia,
             model_year="1995",
             timediff_seconds=32400,
             coord_name="Indonesia",
             place="Indonesia")

  glosstideslat(location=STaiwan,
             model_year="1993",
             timediff_seconds=32400,
             coord_name="Taiwan",
             place="SouthTaiwan",
             minlat = 21,
             maxlat = 24.9999)

########################################################################################################
# Chaetodon lunula: Mar-Jul, peak Jun-Jul (release 250 all months but 500 for Jun and Jul);  within the hour preceding sunset; during the week before the full moon
########################################################################################################
  
  #get Mar-Jul
  start_date <- as.POSIXct("2003-03-01", tz = "UTC")
  end_date <- as.POSIXct("2003-07-31", tz = "UTC") 
  list_of_days <- seq(from = start_date, to = end_date, by = "day")
  
  #get weeks before full moon
  full<-lunar.phase(list_of_days) # get lunar phases of all days
  tolerance <- 0.1 #not perfectly pi so we need a tolerance
  full_moon_indices <- which(abs(full - pi) < tolerance)   #full moons are pi
  weekbeforefullindices<-c() #blank vector for week before
  #get week before each full moon
  for(i in 1:length(full_moon_indices)){
    daybefore1<-full_moon_indices[i]-1
    daybefore2<-full_moon_indices[i]-2
    daybefore3<-full_moon_indices[i]-3
    daybefore4<-full_moon_indices[i]-4
    daybefore5<-full_moon_indices[i]-5
    daybefore6<-full_moon_indices[i]-6
    daybefore7<-full_moon_indices[i]-7
    weekbeforefullindices<<-c(weekbeforefullindices,daybefore1,daybefore2,daybefore3,daybefore4,daybefore5,daybefore6,daybefore7)
  }
  filteredweekbeforefullindices <- weekbeforefullindices[weekbeforefullindices >= 0] #remove any negative numbers
  full_moon_dates <- list_of_days[filteredweekbeforefullindices]   #get days before full moon

  #repeat times for all coordinates west
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(westrelease$lat, westrelease$lon, westrelease$island,westrelease$timezone,westrelease$time.diff, sep = ",")
  annoyingtimes<-expand.grid(annoying,full_moon_dates)  #get all combinations
  annoyingtimes2<- annoyingtimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code

  #get the hour within sunset by release point
  sunsettimes<-c() #blank vector to save times to
  #for each row get the sunset time in UTC
  for(i in 1:length(annoyingtimes2$Var2)){
    sunset_time <- sunriset(
      matrix(c(annoyingtimes2$lon[i], annoyingtimes2$lat[i]), nrow = 1),
      annoyingtimes2$Var2[i],
      direction = 'sunset',
      POSIXct.out = TRUE
    )
    sunsettimes<<-c(sunsettimes,sunset_time$time)
  }
  annoyingtimes2$sunset<-sunsettimes
  #since release is within hour preceding sunset release thirty minutes before sunset
  annoyingtimes2$release_time<-annoyingtimes2$sunset - 1800
  
  #add column for number of release particles to have a "peak"
  annoyingtimes2$month<- format(annoyingtimes2$Var2, "%b") #get the month
  annoyingtimes2$numberparticles<- ifelse(annoyingtimes2$month == "Jun" | annoyingtimes2$month == "Jul", 500, 250)
  
  write.csv(annoyingtimes2,"Clunula_releasefromwest_2003.csv") #print file for each year
  
  #repeat times for all coordinates south
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(southrelease$lat, southrelease$lon, southrelease$island,southrelease$timezone,southrelease$time.diff, sep = ",")
  annoyingtimes<-expand.grid(annoying,full_moon_dates)  #get all combinations
  annoyingtimes2<- annoyingtimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  
  #get the hour within sunset by release point
  sunsettimes<-c() #blank vector to save times to
  #for each row get the sunset time in UTC
  for(i in 1:length(annoyingtimes2$Var2)){
    sunset_time <- sunriset(
      matrix(c(annoyingtimes2$lon[i], annoyingtimes2$lat[i]), nrow = 1),
      annoyingtimes2$Var2[i],
      direction = 'sunset',
      POSIXct.out = TRUE
    )
    sunsettimes<<-c(sunsettimes,sunset_time$time)
  }
  annoyingtimes2$sunset<-sunsettimes
  #since release is within hour preceding sunset release thirty minutes before sunset
  annoyingtimes2$release_time<-annoyingtimes2$sunset - 1800
  
  #add column for number of release particles to have a "peak"
  annoyingtimes2$month<- format(annoyingtimes2$Var2, "%b") #get the month
  annoyingtimes2$numberparticles<- ifelse(annoyingtimes2$month == "Jun" | annoyingtimes2$month == "Jul", 500, 250)
  
  write.csv(annoyingtimes2,"Clunula_releasefromsouth_2003.csv") #print file for each year
  
  #repeat times for all coordinates hawaii
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(hawaiirelease$lat, hawaiirelease$lon, hawaiirelease$island,hawaiirelease$timezone,hawaiirelease$time.diff, sep = ",")
  annoyingtimes<-expand.grid(annoying,full_moon_dates)  #get all combinations
  annoyingtimes2<- annoyingtimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  
  #get the hour within sunset by release point
  sunsettimes<-c() #blank vector to save times to
  #for each row get the sunset time in UTC
  for(i in 1:length(annoyingtimes2$Var2)){
    sunset_time <- sunriset(
      matrix(c(annoyingtimes2$lon[i], annoyingtimes2$lat[i]), nrow = 1),
      annoyingtimes2$Var2[i],
      direction = 'sunset',
      POSIXct.out = TRUE
    )
    sunsettimes<<-c(sunsettimes,sunset_time$time)
  }
  annoyingtimes2$sunset<-sunsettimes
  #since release is within hour preceding sunset release thirty minutes before sunset
  annoyingtimes2$release_time<-annoyingtimes2$sunset - 1800
  
  #add column for number of release particles to have a "peak"
  annoyingtimes2$month<- format(annoyingtimes2$Var2, "%b") #get the month
  annoyingtimes2$numberparticles<- ifelse(annoyingtimes2$month == "Jun" | annoyingtimes2$month == "Jul", 500, 250)
  
  write.csv(annoyingtimes2,"Clunula_releasefromhawaii_2003.csv") #print file for each year
  
  
########################################################################################################
# Gymnomuraena zebra: warmer months? (May-Sep); evening 6pm and night 11pm; all lunar phases
########################################################################################################
  #get May to Sep release times
  start_date <- as.POSIXct("2002-05-01 18:00:00", tz = "UTC")
  end_date <- as.POSIXct("2002-09-30 18:00:00", tz = "UTC") 
  list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
  
  start_date <- as.POSIXct("2002-05-01 23:00:00", tz = "UTC")
  end_date <- as.POSIXct("2002-09-30 23:00:00", tz = "UTC") 
  list_of_days2 <- seq(from = start_date, to = end_date, by = "day")
  
  #merge all times
  lists_days<-c(list_of_days1,list_of_days2)
  #convert to seconds from
  lists_days_inseconds<-as.numeric(lists_days)
  
  #repeat times for all coordinates south
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(southrelease$lat, southrelease$lon, southrelease$island,southrelease$timezone,southrelease$time.diff, sep = ",")
  southreleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  southreleasetimes2<- southreleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  southreleasetimes2$time.diff<-as.numeric(southreleasetimes2$time.diff) #make sure numeric
  southreleasetimes2$Var2<-as.numeric(southreleasetimes2$Var2) #make sure numeric
  southreleasetimes2$release_time<-southreleasetimes2$Var2-southreleasetimes2$time.diff #get the time for each timezone
  southreleasetimes2$numberparticles<-125
  write.csv(southreleasetimes2,"Gzebra_releasefromsouth_2002.csv") #print file for each year
 
  #repeat times for all coordinates west
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(westrelease$lat, westrelease$lon, westrelease$island,westrelease$timezone,westrelease$time.diff, sep = ",")
  westreleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  westreleasetimes2<- westreleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  westreleasetimes2$time.diff<-as.numeric(westreleasetimes2$time.diff) #make sure numeric
  westreleasetimes2$Var2<-as.numeric(westreleasetimes2$Var2) #make sure numeric
  westreleasetimes2$release_time<-westreleasetimes2$Var2-westreleasetimes2$time.diff #get the time for each timezone
  westreleasetimes2$numberparticles<-125
  write.csv(westreleasetimes2,"Gzebra_releasefromwest_2002.csv") #print file for each year
  
  #repeat times for all coordinates hawaii
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(hawaiirelease$lat, hawaiirelease$lon, hawaiirelease$island,hawaiirelease$timezone,hawaiirelease$time.diff, sep = ",")
  hawaiireleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  hawaiireleasetimes2<- hawaiireleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  hawaiireleasetimes2$time.diff<-as.numeric(hawaiireleasetimes2$time.diff) #make sure numeric
  hawaiireleasetimes2$Var2<-as.numeric(hawaiireleasetimes2$Var2) #make sure numeric
  hawaiireleasetimes2$release_time<-hawaiireleasetimes2$Var2-hawaiireleasetimes2$time.diff #get the time for each timezone
  hawaiireleasetimes2$numberparticles<-125
  write.csv(hawaiireleasetimes2,"Gzebra_releasefromhawaii_2002.csv") #print file for each year
  


########################################################################################################
# Heterocentrotus mamillatus: Jul-Dec; low tide at night (L tide 9pm-4am); new and full moon (3 day range)
########################################################################################################
  #tide stations: 
  #South release
  #Howland Island = Howland Island
  #Baker Island = Howland Island
  #Johnston = Johnston Atoll
  #Kiribati = Christmas Island
  #Kingman = Palmyra Island
  #Palmyra = Palmyra Island
  #Marshall Islands = Majuro Atoll
  #Micronesia = CHUUK, MOEN ISLAND
  #Wake Island = Wake Island, Pacific Ocean
  
  #West Release
  #China = see below, use N taiwan tides
  #Indonesia = see below, use tides from Bitung from GLOSS data
  #Japan = see below, use several GLOSS stations by latitudes
  #Philippines = see below, use 2 GLOSS stations by latitudes
  #Taiwan = see below, use 2 GLOSS stations by latitudes

  #Guam  = Pago Bay, Guam
  #South of Guam = Pago Bay, Guam
  #Palau = Malakal Harbor, Palau Island
  #Northern Mariana Islands = Saipan Harbor, Saipan Island
  
  
  #Hawaii Release
  #Big Island = Hilo, HI
  #Maui Nui = Kahului, Kahului Harbor
  #Oahu = Honolulu
  #Kauai = Nawiliwili
  #NWHI = Sand Island, Midway Islands
  
  #write function for NOAA tidal stations
  PencilUrchin<-function(year,tidalstation,coord,coord_name,place){
  #FIRST: DAYS OF THE YEAR
  #get Jul to December release times
  firstday<-paste(year,"-05-01 18:00:00",sep="")
  secondday<-paste(year,"-07-31 18:00:00",sep="")
  start_date <- as.POSIXct(firstday, tz = "UTC")
  end_date <- as.POSIXct(secondday, tz = "UTC") 
  list_of_days1 <- seq(from = start_date, to = end_date, by = "day")

  #SECOND: LUNAR DAYS
  #subset day before of and after new and full moon
  full<-lunar.phase(list_of_days1) # get lunar phases of all days
  tolerance <- 0.1 #not perfectly pi so we need a tolerance
  full_moon_indices <- which(abs(full - pi) < tolerance)   #full moons are pi
  tolerance2 <- 0.2 #not perfectly 0 so we need a tolerance
  new_moon_indices<- which(abs(full-0) < tolerance2) # get new moons (0)
  moon_indices<-c(full_moon_indices,new_moon_indices)
  indices<-c() #blank vector for week before
  #get week before each full moon
  for(i in 1:length(moon_indices)){
    dayof<-moon_indices[i]
    daybefore<-moon_indices[i]-1
    dayafter<-moon_indices[i]+1
    indices<-c(indices,dayof,daybefore,dayafter)
  }
  filteredindices <- indices[indices >= 0] #remove any negative numbers
  moon_dates <- list_of_days1[filteredindices]   #get days around new and full moon
  
  #LAST: LOW TIDES AT NIGHT
  startday<-paste(year,"-05-01",sep = "")
  endday<-paste(year,"-07-31",sep = "")
  subordinate_tide = tide_level(tidalstation,
                                start_date = startday,
                                end_date = endday,
                                data_interval = "high-low",
                                tide_unit = "meters",
                                verbose = TRUE)
  #only keep low tides
  subordinate_tide<-subordinate_tide[subordinate_tide$tide_type == "L",]
  subordinate_tide_night <- subordinate_tide %>%
    filter({
      h <- as.integer(format(tide_time, "%H"))
      h >= 21 | h < 4
    })
  
  #MERGING THE SUBSETS
  # night tides around full/new moons in July to December
  subordinate_tide_night_moon<-subordinate_tide_night %>%
    filter(
      format(tide_time, "%m-%d") %in% format(moon_dates, "%m-%d")
    )
  releasedays_inseconds<-as.numeric(subordinate_tide_night_moon$tide_time) #convert to seconds
  #subset by region that tides are relevant for
  southrelease_subset<-coord[coord$island==coord_name,]
  #repeat times for all coordinates
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
  annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
  annoyingtimes2<- annoyingtimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  annoyingtimes2$release_time<-annoyingtimes2$Var2
  annoyingtimes2$numberparticles<-250
  write.csv(annoyingtimes2,paste("Hmamillatus_",place,"_",year,".csv",sep = "")) #print file for each tidal region
  }
  
  #South release
  #Johnston = Johnston Atoll
  #Marshall Islands = Majuro Atoll
  #Micronesia = CHUUK, MOEN ISLAND
  #Wake Island = Wake Island, Pacific Ocean
  
  #West release
  #Palau = Malakal Harbor, Palau Island
  #Northern Mariana Islands = Saipan Harbor, Saipan Island
  
  #Hawaii Release
  #Big Island = Hilo, HI
  #Maui Nui = Kahului, Kahului Harbor
  #Oahu = Honolulu
  #NWHI = Sand Island, Midway Islands
  
  PencilUrchin(year="2002",
               tidalstation="Majuro Atoll",
               coord=southrelease,
               coord_name="Micronesia",
               place="Micronesia")
  
  PencilUrchin2<-function(year,tidalstation,coord,coord_name1,coord_name2,place){
    #FIRST: DAYS OF THE YEAR
    #get Jul to December release times
    firstday<-paste(year,"-05-01 18:00:00",sep="")
    secondday<-paste(year,"-07-31 18:00:00",sep="")
    start_date <- as.POSIXct(firstday, tz = "UTC")
    end_date <- as.POSIXct(secondday, tz = "UTC") 
    list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
    
    #SECOND: LUNAR DAYS
    #subset day before of and after new and full moon
    full<-lunar.phase(list_of_days1) # get lunar phases of all days
    tolerance <- 0.1 #not perfectly pi so we need a tolerance
    full_moon_indices <- which(abs(full - pi) < tolerance)   #full moons are pi
    tolerance2 <- 0.2 #not perfectly 0 so we need a tolerance
    new_moon_indices<- which(abs(full-0) < tolerance2) # get new moons (0)
    moon_indices<-c(full_moon_indices,new_moon_indices)
    indices<-c() #blank vector for week before
    #get week before each full moon
    for(i in 1:length(moon_indices)){
      dayof<-moon_indices[i]
      daybefore<-moon_indices[i]-1
      dayafter<-moon_indices[i]+1
      indices<-c(indices,dayof,daybefore,dayafter)
    }
    filteredindices <- indices[indices >= 0] #remove any negative numbers
    moon_dates <- list_of_days1[filteredindices]   #get days around new and full moon
    
    #LAST: LOW TIDES AT NIGHT
    startday<-paste(year,"-05-01",sep = "")
    endday<-paste(year,"-07-31",sep = "")
    subordinate_tide = tide_level(tidalstation,
                                  start_date = startday,
                                  end_date = endday,
                                  data_interval = "high-low",
                                  tide_unit = "meters",
                                  verbose = TRUE)
    #only keep low tides
    subordinate_tide<-subordinate_tide[subordinate_tide$tide_type == "L",]
    subordinate_tide_night <- subordinate_tide %>%
      filter({
        h <- as.integer(format(tide_time, "%H"))
        h >= 21 | h < 4
      })
    
    #MERGING THE SUBSETS
    # night tides around full/new moons in July to December
    subordinate_tide_night_moon<-subordinate_tide_night %>%
      filter(
        format(tide_time, "%m-%d") %in% format(moon_dates, "%m-%d")
      )
    releasedays_inseconds<-as.numeric(subordinate_tide_night_moon$tide_time) #convert to seconds
    #subset by region that tides are relevant for
    southrelease_subset<-coord[coord$island==coord_name1 | coord$island==coord_name2,]
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$release_time<-annoyingtimes2$Var2
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Hmamillatus_",place,"_",year,".csv",sep = "")) #print file for each tidal region
  }
  
  # southrelease
  #Howland Island = Howland Island
  #Baker Island = Howland Island
  #Kingman = Palmyra Island
  #Palmyra = Palmyra Island
  # Kiritibati = "Christmas Island"
  # Kiritimati = "Christmas Island"
  
  #hawaiirelease
  # Niihau = "Nawiliwili"
  #Kauai = Nawiliwili
  
  # west release
  #Guam  = Pago Bay, Guam
  #South of Guam = Pago Bay, Guam
  
  PencilUrchin2(year="2002",
               tidalstation="Pago Bay, Guam",
               coord=westrelease,
               coord_name1="Guam",
               coord_name2 = "South of Guam",
               place="Guam")

  PencilUrchinGLOSS<-function(model_year,location,coord,coord_name,place,timediff_seconds){
    #FIRST: DAYS OF THE YEAR
    #get Jul to December release times
    firstday<-paste(model_year,"-05-01 18:00:00",sep="")
    secondday<-paste(model_year,"-07-31 18:00:00",sep="")
    start_date <- as.POSIXct(firstday, tz = "UTC")
    end_date <- as.POSIXct(secondday, tz = "UTC") 
    list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
    
    #SECOND: LUNAR DAYS
    #subset day before of and after new and full moon
    full<-lunar.phase(list_of_days1) # get lunar phases of all days
    tolerance <- 0.1 #not perfectly pi so we need a tolerance
    full_moon_indices <- which(abs(full - pi) < tolerance)   #full moons are pi
    tolerance2 <- 0.2 #not perfectly 0 so we need a tolerance
    new_moon_indices<- which(abs(full-0) < tolerance2) # get new moons (0)
    moon_indices<-c(full_moon_indices,new_moon_indices)
    indices<-c() #blank vector for week before
    #get week before each full moon
    for(i in 1:length(moon_indices)){
      dayof<-moon_indices[i]
      daybefore<-moon_indices[i]-1
      dayafter<-moon_indices[i]+1
      indices<-c(indices,dayof,daybefore,dayafter)
    }
    filteredindices <- indices[indices >= 0] #remove any negative numbers
    moon_dates <- list_of_days1[filteredindices]   #get days around new and full moon
    
    #LAST: LOW TIDES AT NIGHT
    colnames(location)<-c("year","month","day","hour","height") #rename columns
    location <- subset(location, year %in% model_year) #subset years of interest
    location<- subset(location, month %in% c(05:07)) #subset months of interest
    location$time <- datetime_posixct_lubridate <- make_datetime(location$year, location$month, location$day, location$hour, 0, 0, tz = "UTC") #get the times (GLOSS data is in UTC)
    location <- location[order(location$time), ] #order by time
    #get local max and min for high and low tides
    location_peaks <- location %>%
      mutate(
        tide = case_when(
          height > lag(height) & height >= lead(height) ~ "H",
          height < lag(height) & height <= lead(height) ~ "L",
          TRUE ~ NA_character_
        )
      ) %>%
      filter(!is.na(tide))
    location_peaks$localtime<-location_peaks$time+timediff_seconds #convert to local time
    location_peaks <- location_peaks[order(location_peaks$localtime), ] #make sure still ordered by time
    
    #only keep low tides
    subordinate_tide<-location_peaks[location_peaks$tide == "L",]
    subordinate_tide_night <- subordinate_tide %>%
      filter({
        h <- as.integer(format(localtime, "%H"))
        h >= 21 | h < 4
      })
    
    #MERGING THE SUBSETS
    # night tides around full/new moons in July to December
    subordinate_tide_night_moon<-subordinate_tide_night %>%
      filter(
        format(localtime, "%m-%d") %in% format(moon_dates, "%m-%d")
      )
    releasedays_inseconds<-as.numeric(subordinate_tide_night_moon$localtime) #convert to seconds
    #subset by region that tides are relevant for
    southrelease_subset<-coord[coord$island==coord_name,]
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff)
    annoyingtimes2$release_time<-annoyingtimes2$Var2 - annoyingtimes2$time.diff
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Hmamillatus_",place,"_",model_year,".csv",sep = "")) #print file for each tidal region
  }
  
  PencilUrchinGLOSSlat<-function(model_year,location,coord,coord_name,place,timediff_seconds,minlat,maxlat){
    #FIRST: DAYS OF THE YEAR
    #get Jul to December release times
    firstday<-paste(model_year,"-05-01 18:00:00",sep="")
    secondday<-paste(model_year,"-07-31 18:00:00",sep="")
    start_date <- as.POSIXct(firstday, tz = "UTC")
    end_date <- as.POSIXct(secondday, tz = "UTC") 
    list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
    
    #SECOND: LUNAR DAYS
    #subset day before of and after new and full moon
    full<-lunar.phase(list_of_days1) # get lunar phases of all days
    tolerance <- 0.1 #not perfectly pi so we need a tolerance
    full_moon_indices <- which(abs(full - pi) < tolerance)   #full moons are pi
    tolerance2 <- 0.2 #not perfectly 0 so we need a tolerance
    new_moon_indices<- which(abs(full-0) < tolerance2) # get new moons (0)
    moon_indices<-c(full_moon_indices,new_moon_indices)
    indices<-c() #blank vector for week before
    #get week before each full moon
    for(i in 1:length(moon_indices)){
      dayof<-moon_indices[i]
      daybefore<-moon_indices[i]-1
      dayafter<-moon_indices[i]+1
      indices<-c(indices,dayof,daybefore,dayafter)
    }
    filteredindices <- indices[indices >= 0] #remove any negative numbers
    moon_dates <- list_of_days1[filteredindices]   #get days around new and full moon
    
    #LAST: LOW TIDES AT NIGHT
    colnames(location)<-c("year","month","day","hour","height") #rename columns
    location <- subset(location, year %in% model_year) #subset years of interest
    location<- subset(location, month %in% c(05:07)) #subset months of interest
    location$time <- datetime_posixct_lubridate <- make_datetime(location$year, location$month, location$day, location$hour, 0, 0, tz = "UTC") #get the times (GLOSS data is in UTC)
    location <- location[order(location$time), ] #order by time
    #get local max and min for high and low tides
    location_peaks <- location %>%
      mutate(
        tide = case_when(
          height > lag(height) & height >= lead(height) ~ "H",
          height < lag(height) & height <= lead(height) ~ "L",
          TRUE ~ NA_character_
        )
      ) %>%
      filter(!is.na(tide))
    location_peaks$localtime<-location_peaks$time+timediff_seconds #convert to local time
    location_peaks <- location_peaks[order(location_peaks$localtime), ] #make sure still ordered by time
    
    #only keep low tides
    subordinate_tide<-location_peaks[location_peaks$tide == "L",]
    subordinate_tide_night <- subordinate_tide %>%
      filter({
        h <- as.integer(format(localtime, "%H"))
        h >= 21 | h < 4
      })
    
    #MERGING THE SUBSETS
    # night tides around full/new moons in July to December
    subordinate_tide_night_moon<-subordinate_tide_night %>%
      filter(
        format(localtime, "%m-%d") %in% format(moon_dates, "%m-%d")
      )
    releasedays_inseconds<-as.numeric(subordinate_tide_night_moon$localtime) #convert to seconds
    #subset by region that tides are relevant for
    southrelease_subset<-coord[coord$island==coord_name,]
    southrelease_subset <- southrelease_subset %>%
      filter(lat >= minlat, lat <= maxlat)
    
    #repeat times for all coordinates
    #merge all columns of release into 1 column for expand.grid
    annoying<-paste(southrelease_subset$lat, southrelease_subset$lon, southrelease_subset$island,southrelease_subset$timezone,southrelease_subset$time.diff, sep = ",")
    annoyingtimes<-expand.grid(annoying,releasedays_inseconds)  #get all combinations
    annoyingtimes2<- annoyingtimes %>%  
      separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
    annoyingtimes2$time.diff<-as.numeric(annoyingtimes2$time.diff)
    annoyingtimes2$release_time<-annoyingtimes2$Var2 - annoyingtimes2$time.diff
    annoyingtimes2$numberparticles<-250
    write.csv(annoyingtimes2,paste("Hmamillatus_",place,"_",model_year,".csv",sep = "")) #print file for each tidal region
  }
  
  #West Release
  #China = see below, use N taiwan tides, NTaiwan, 28800 time difference
  #Indonesia = see below, use tides from Bitung from GLOSS data (Indonesia), 28800 time difference

  PencilUrchinGLOSS(model_year="2002",
                    location= STaiwan,
                    coord = westrelease,
                    coord_name="Taiwan",
                    place="Taiwan",
                    timediff_seconds=28800)
  
  #Japan = see below, use several GLOSS stations by latitudes
  #Philippines = see below, use 2 GLOSS stations by latitudes
  #Taiwan = see below, use 2 GLOSS stations by latitudes
  #Japan
  Ishigaki<-read.csv("Ishigaki_hourly_tides.csv", stringsAsFactors=F) # for lat 24, 32400 seconds difference
  Naha<-read.csv("Naha_hourly_tide.csv", stringsAsFactors=F)  #for lat 26-27.4, 32400 seconds difference
  Naze<-read.csv("Naze_hourly_tides.csv", stringsAsFactors=F) #for lat 27.6-28.9, 32400 seconds difference
  Nishinoomote<-read.csv("Nishinoomote_hourly_tides.csv", stringsAsFactors=F) #for lat 29-31, 32400 seconds difference
  #Philippines
  SPhilippines<-read.csv("CurrimaoNorthPhilippines_hourly_tides.csv", stringsAsFactors=F) #for lat 8-15, 28800 seconds difference
  NPhilippines<-read.csv("LegaspiPhilippines_hourly_tides.csv", stringsAsFactors=F) #for lat 20, 28800 seconds difference
  #Taiwan/China - mainland china has no public tidal data so either use taiwan or just remove from everything
  NTaiwan<-read.csv("KeelungTaiwanNorth_hourlytides.csv", stringsAsFactors=F) #for lat 25-28, 28800 time difference
  STaiwan<-read.csv("KaohsiungTaiwanSouth_hourlytides.csv", stringsAsFactors=F)  # for lat 21-24, 28800 time difference
  
  PencilUrchinGLOSSlat(model_year="1993",
                       location=NTaiwan,
                       coord = westrelease,
                       coord_name="Taiwan",
                       place="NTaiwan",
                       timediff_seconds=28800,
                       minlat = 25,
                       maxlat = 28)
  
########################################################################################################
# Echinometra mathaei: May-Dec; all tides/time of day 6am and 8pm (morning and night); all lunar
########################################################################################################
  #get May to December release times
  start_date <- as.POSIXct("2002-05-01 18:00:00", tz = "UTC")
  end_date <- as.POSIXct("2002-12-31 18:00:00", tz = "UTC") 
  list_of_days1 <- seq(from = start_date, to = end_date, by = "day")
  
  start_date <- as.POSIXct("2002-05-01 06:00:00", tz = "UTC")
  end_date <- as.POSIXct("2002-12-31 06:00:00", tz = "UTC") 
  list_of_days2 <- seq(from = start_date, to = end_date, by = "day")
 
  #merge all times
  lists_days<-c(list_of_days1,list_of_days2)
  #convert to seconds from
  lists_days_inseconds<-as.numeric(lists_days)
  
  #repeat times for all coordinates south
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(southrelease$lat, southrelease$lon, southrelease$island,southrelease$timezone,southrelease$time.diff, sep = ",")
  southreleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  southreleasetimes2<- southreleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  southreleasetimes2$time.diff<-as.numeric(southreleasetimes2$time.diff) #make sure numeric
  southreleasetimes2$Var2<-as.numeric(southreleasetimes2$Var2) #make sure numeric
  southreleasetimes2$release_time<-southreleasetimes2$Var2-southreleasetimes2$time.diff #get the time for each timezone
  southreleasetimes2$numberparticles<-125
  write.csv(southreleasetimes2,"Emathaei_releasefromsouth_2002.csv") #print file for each year
  
  #repeat times for all coordinates west
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(westrelease$lat, westrelease$lon, westrelease$island,westrelease$timezone,westrelease$time.diff, sep = ",")
  westreleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  westreleasetimes2<- westreleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  westreleasetimes2$time.diff<-as.numeric(westreleasetimes2$time.diff) #make sure numeric
  westreleasetimes2$Var2<-as.numeric(westreleasetimes2$Var2) #make sure numeric
  westreleasetimes2$release_time<-westreleasetimes2$Var2-westreleasetimes2$time.diff #get the time for each timezone
  westreleasetimes2$numberparticles<-125
  write.csv(westreleasetimes2,"Emathaei_releasefromwest_2002.csv") #print file for each year
  
  #repeat times for all coordinates hawaii
  #merge all columns of release into 1 column for expand.grid
  annoying<-paste(hawaiirelease$lat, hawaiirelease$lon, hawaiirelease$island,hawaiirelease$timezone,hawaiirelease$time.diff, sep = ",")
  hawaiireleasetimes<-expand.grid(annoying,lists_days_inseconds)  #get all combinations
  hawaiireleasetimes2<- hawaiireleasetimes %>%  
    separate(Var1, into = c("lat", "lon","island","timezone","time.diff"), sep = ",") #separate back out because I can't figure out better cleaner code
  hawaiireleasetimes2$time.diff<-as.numeric(hawaiireleasetimes2$time.diff) #make sure numeric
  hawaiireleasetimes2$Var2<-as.numeric(hawaiireleasetimes2$Var2) #make sure numeric
  hawaiireleasetimes2$release_time<-hawaiireleasetimes2$Var2-hawaiireleasetimes2$time.diff #get the time for each timezone
  hawaiireleasetimes2$numberparticles<-125
  write.csv(hawaiireleasetimes2,"Emathaei_releasefromhawaii_2002.csv") #print file for each year

  
####################################################################   
# merge tidal files together so not so many
##################################################################
  folder_noaa <- "/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/species_release/ReleasePoints/noaa"
  files_noaa <- list.files(folder_noaa, pattern = "\\_2002.csv$", full.names = TRUE)
  
  # read and combine
  merged_noaa <- do.call(
    rbind,
    lapply(files_noaa, read.csv, stringsAsFactors = FALSE)
  )

  write.csv(merged_noaa, "/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/species_release/ReleasePoints/Hmammilatus_mergednoaa_2002.csv", row.names = FALSE)
  
####################################################################   
  # fixing my mistake with release sites being names not numbers
####################################################################
  folder_to_fix<-"/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/species_release/heterocentrotus/merged"
  new_folder<-file.path("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/species_release/heterocentrotus/final")
  files<-list.files(folder_to_fix,full.names = TRUE)
  dir.create(new_folder)
  for(f in files){
    stupidtime<-read.csv(f)
   country_codes<-c(
     "Big Island" = 1,
     "Maui Nui" = 2,
     "Oahu" = 3,
     "Kauai" = 4,
     "Niihau" = 5,
     "NWHI" = 6,
     "Baker Island" = 7,
     "Howland Island" = 8,
     "Johnston" = 9,
     "Kingman"  = 10,
     "Kiritibati" = 11,
     "Kiritimati" = 12,
     "Marshall Islands" = 13,
     "Micronesia" = 14,
     "Palmyra" = 15,
     "Wake Island" = 16,
     "China" = 17,
     "Guam" = 18,
     "Indonesia" = 19,
     "Japan" = 20,
     "Northern Mariana Islands" = 21,
     "Palau" = 22,
     "Philippines"  = 23,
     "South of Guam" = 24,
     "Taiwan" = 25
   )
   stupidtime$site_id<-country_codes[stupidtime$island]
    write.csv(stupidtime,file.path(new_folder,basename(f)))
  }
  
####################################################################   
  # fixing my mistake with NOAA tidal data already writing in UTC then adding the time difference
####################################################################
  folder_to_fix<-"/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/acanthurus/NOAAtides"
  new_folder<-file.path("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/acanthurus/fixedNOAA")
  dir.create(new_folder)
  files<-list.files(folder_to_fix,full.names = TRUE)
  for(f in files){
    stupidtime<-read.csv(f)
    stupidtime$release_time<-NULL
    names(stupidtime)[names(stupidtime) == "Var2"] <-"release_time"
    write.csv(stupidtime,file.path(new_folder,basename(f)))
  }
####################################################################   
  # fixing my mistake with time differences addition when it was suppose to be subtractions
####################################################################
  folder_to_fix<-"/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/echinometra"
  new_folder<-file.path("/Users/taylorely/Documents/Grad_Work/Chapter2_Modeling/echinometra/fixed")
  files<-list.files(folder_to_fix,full.names = TRUE)
  dir.create(new_folder)
  for(f in files){
    stupidtime<-read.csv(f)
    stupidtime$release_time<-stupidtime$Var2-stupidtime$time.diff
    write.csv(stupidtime,file.path(new_folder,basename(f)))
  }
